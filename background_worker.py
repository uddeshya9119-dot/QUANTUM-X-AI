"""Optional background draft queue. Requires UM_WORKER_TOKEN and UM_TASK_DB on persistent disk.
Run API and python background_worker.py as separate processes with the same environment.
"""
import asyncio
import os
import sqlite3
import time
import uuid
import json
import hmac
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/background")

def db():
    path = os.environ.get("UM_TASK_DB")
    if not path:
        raise RuntimeError("Configure UM_TASK_DB on persistent disk")
    con = sqlite3.connect(path, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS bg_tasks (
        id TEXT PRIMARY KEY, steps TEXT NOT NULL, pos INTEGER NOT NULL,
        status TEXT NOT NULL, results TEXT NOT NULL, failures INTEGER NOT NULL,
        next_at REAL NOT NULL, lease TEXT, lease_until REAL)""")
    con.commit()
    return con

def auth(token):
    expected = os.environ.get("UM_WORKER_TOKEN", "")
    if not expected or not token or not hmac.compare_digest(expected, token):
        raise HTTPException(403, "Worker token required")

class Job(BaseModel):
    steps: list[str]

@router.post("/tasks")
def create(job: Job, x_worker_token: str = Header(default="")):
    auth(x_worker_token)
    steps = [s.strip() for s in job.steps if s.strip()]
    if not 1 <= len(steps) <= 20 or any(len(s)>1500 for s in steps):
        raise HTTPException(400, "Invalid steps")
    tid = str(uuid.uuid4())
    with db() as c:
        c.execute("INSERT INTO bg_tasks VALUES (?,?,0,'queued','[]',0,0,NULL,NULL)", (tid,json.dumps(steps)))
    return {"id": tid}

@router.get("/tasks/{tid}")
def get(tid: str, x_worker_token: str = Header(default="")):
    auth(x_worker_token)
    with db() as c:
        row = c.execute("SELECT * FROM bg_tasks WHERE id=?", (tid,)).fetchone()
    if not row: raise HTTPException(404)
    return {k: row[k] for k in ("id","pos","status","failures")} | {
        "steps": json.loads(row["steps"]), "results": json.loads(row["results"])}

@router.post("/tasks/{tid}/stop")
def stop(tid: str, x_worker_token: str = Header(default="")):
    auth(x_worker_token)
    with db() as c:
        n = c.execute("UPDATE bg_tasks SET status='stopped',lease=NULL WHERE id=? AND status IN ('queued','running','failed')", (tid,)).rowcount
    return {"stopped": bool(n)}

async def work():
    from main import team, TeamRequest
    heartbeat_path = os.environ.get("UM_WORKER_HEARTBEAT_FILE", "/tmp/umai-worker-heartbeat")
    while True:
        # A fresh heartbeat lets the API report whether a separate worker is alive.
        try:
            with open(heartbeat_path, "w", encoding="utf-8") as heartbeat:
                heartbeat.write(str(time.time()))
        except OSError:
            pass
        lease = str(uuid.uuid4())
        now = time.time()
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("""SELECT * FROM bg_tasks WHERE
              (status='queued' AND next_at<=?) OR (status='running' AND lease_until<?)
              ORDER BY next_at LIMIT 1""", (now,now)).fetchone()
            if row:
                c.execute("UPDATE bg_tasks SET status='running',lease=?,lease_until=? WHERE id=?",
                          (lease,now+600,row["id"]))
        if not row:
            await asyncio.sleep(2)
            continue
        try:
            steps = json.loads(row["steps"])
            results = json.loads(row["results"])
            result = await asyncio.wait_for(team(TeamRequest(goal="Draft only, no external actions. Step: "+steps[row["pos"]] + "\\nPrior results: "+json.dumps(results)[-2500:])), 300)
            results.append(result["draft"])
            pos = row["pos"]+1
            with db() as c:
                c.execute("""UPDATE bg_tasks SET pos=?,results=?,status=?,failures=0,next_at=0,lease=NULL
                  WHERE id=? AND lease=? AND status='running'""",
                  (pos,json.dumps(results), "completed" if pos==len(steps) else "queued",row["id"],lease))
        except Exception:
            failures = row["failures"]+1
            with db() as c:
                c.execute("""UPDATE bg_tasks SET failures=?,status=?,next_at=?,lease=NULL
                  WHERE id=? AND lease=? AND status='running'""",
                  (failures,"failed" if failures>=3 else "queued",time.time()+2**failures,row["id"],lease))
        await asyncio.sleep(0.1)

if __name__ == "__main__":
    asyncio.run(work())
