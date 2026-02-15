"""
Production SQLite database layer — CRM, Conversations, Appointments, Campaigns, Audit
Plus new tables for users and properties to support owner/renter platform.
"""
import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from loguru import logger

DB_PATH = "data/crm.db"

def _conn():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA foreign_keys=ON")
    return c

def _parse(d: dict, list_fields=()) -> dict:
    for f in list_fields:
        if f in d and d[f]:
            try:
                d[f] = json.loads(d[f])
            except Exception:
                d[f] = []
        elif f in d:
            d[f] = []
    return d

LIST_FIELDS_LEAD = ("competitor_mentions", "objections", "risk_flags", "tags", "action_items")
LIST_FIELDS_CONV = ("transcript", "objections", "action_items")

def init_db():
    conn = _conn()
    c = conn.cursor()
    c.executescript("""
    -- Existing CRM tables
    CREATE TABLE IF NOT EXISTS leads (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL DEFAULT 'Unknown',
        phone TEXT DEFAULT '',
        email TEXT DEFAULT '',
        channel TEXT DEFAULT 'chat',
        status TEXT DEFAULT 'NEW',
        lead_score INTEGER DEFAULT 0,
        intent TEXT DEFAULT '',
        location TEXT DEFAULT '',
        budget_min INTEGER DEFAULT 0,
        budget_max INTEGER DEFAULT 0,
        bedrooms INTEGER DEFAULT 0,
        timeline TEXT DEFAULT '',
        motivation TEXT DEFAULT '',
        urgency TEXT DEFAULT 'LOW',
        financing TEXT DEFAULT '',
        property_type TEXT DEFAULT 'residential',
        notes TEXT DEFAULT '',
        next_action TEXT DEFAULT '',
        action_items TEXT DEFAULT '[]',
        competitor_mentions TEXT DEFAULT '[]',
        objections TEXT DEFAULT '[]',
        risk_flags TEXT DEFAULT '[]',
        tags TEXT DEFAULT '[]',
        assigned_agent TEXT DEFAULT 'AI Agent',
        conversation_count INTEGER DEFAULT 0,
        created_at TEXT,
        updated_at TEXT,
        last_contact TEXT
    );

    CREATE TABLE IF NOT EXISTS conversations (
        id TEXT PRIMARY KEY,
        lead_id TEXT NOT NULL,
        channel TEXT DEFAULT 'chat',
        started_at TEXT,
        ended_at TEXT,
        transcript TEXT DEFAULT '[]',
        summary TEXT DEFAULT '',
        sentiment TEXT DEFAULT 'NEUTRAL',
        objections TEXT DEFAULT '[]',
        action_items TEXT DEFAULT '[]',
        insights TEXT DEFAULT '{}',
        FOREIGN KEY (lead_id) REFERENCES leads(id)
    );

    CREATE TABLE IF NOT EXISTS appointments (
        id TEXT PRIMARY KEY,
        lead_id TEXT NOT NULL,
        title TEXT DEFAULT 'Property Viewing',
        scheduled_at TEXT,
        duration_minutes INTEGER DEFAULT 60,
        location TEXT DEFAULT '',
        status TEXT DEFAULT 'PENDING',
        property_address TEXT DEFAULT '',
        notes TEXT DEFAULT '',
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (lead_id) REFERENCES leads(id)
    );

    CREATE TABLE IF NOT EXISTS campaigns (
        id TEXT PRIMARY KEY,
        lead_id TEXT NOT NULL,
        campaign_type TEXT DEFAULT 'nurture',
        channel TEXT DEFAULT 'email',
        status TEXT DEFAULT 'PENDING',
        subject TEXT DEFAULT '',
        message_content TEXT DEFAULT '',
        scheduled_at TEXT,
        sent_at TEXT,
        opened_at TEXT,
        response TEXT DEFAULT '',
        FOREIGN KEY (lead_id) REFERENCES leads(id)
    );

    CREATE TABLE IF NOT EXISTS audit_logs (
        id TEXT PRIMARY KEY,
        lead_id TEXT,
        conversation_id TEXT,
        action TEXT,
        agent_name TEXT,
        input_summary TEXT DEFAULT '',
        output_summary TEXT DEFAULT '',
        model_used TEXT DEFAULT '',
        confidence_score REAL DEFAULT 0,
        reasoning TEXT DEFAULT '',
        timestamp TEXT
    );

    -- New tables for owners/renters platform
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('owner', 'renter', 'agent')),
        phone TEXT,
        created_at TEXT,
        last_login TEXT
    );

    CREATE TABLE IF NOT EXISTS properties (
        id TEXT PRIMARY KEY,
        owner_id TEXT NOT NULL,
        address TEXT NOT NULL,
        price INTEGER,
        bedrooms INTEGER,
        bathrooms REAL,
        sqft INTEGER,
        description TEXT,
        status TEXT DEFAULT 'available',
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (owner_id) REFERENCES users(id)
    );

    CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status);
    CREATE INDEX IF NOT EXISTS idx_leads_score ON leads(lead_score);
    CREATE INDEX IF NOT EXISTS idx_conv_lead ON conversations(lead_id);
    CREATE INDEX IF NOT EXISTS idx_appt_lead ON appointments(lead_id);
    CREATE INDEX IF NOT EXISTS idx_audit_lead ON audit_logs(lead_id);
    CREATE INDEX IF NOT EXISTS idx_properties_owner ON properties(owner_id);
    CREATE INDEX IF NOT EXISTS idx_properties_status ON properties(status);
    """)
    conn.commit()
    conn.close()
    logger.info("DB initialized with users and properties tables")

# ========== Existing CRM functions (unchanged) ==========
def create_lead(data: Dict[str, Any]) -> str:
    lid = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = _conn()
    conn.execute("""
        INSERT INTO leads (id,name,phone,email,channel,status,lead_score,intent,location,
            budget_min,budget_max,bedrooms,timeline,motivation,urgency,financing,
            property_type,notes,next_action,action_items,competitor_mentions,objections,
            risk_flags,tags,created_at,updated_at,last_contact)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (lid, data.get("name","Unknown"), data.get("phone",""), data.get("email",""),
          data.get("channel","chat"), data.get("status","NEW"), data.get("lead_score",0),
          data.get("intent",""), data.get("location",""),
          data.get("budget_min",0), data.get("budget_max",0), data.get("bedrooms",0),
          data.get("timeline",""), data.get("motivation",""), data.get("urgency","LOW"),
          data.get("financing",""), data.get("property_type","residential"),
          data.get("notes",""), data.get("next_action",""),
          json.dumps(data.get("action_items",[])), json.dumps(data.get("competitor_mentions",[])),
          json.dumps(data.get("objections",[])), json.dumps(data.get("risk_flags",[])),
          json.dumps(data.get("tags",[])), now, now, now))
    conn.commit()
    conn.close()
    return lid

def get_lead(lid: str) -> Optional[Dict]:
    conn = _conn()
    row = conn.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
    conn.close()
    return _parse(dict(row), LIST_FIELDS_LEAD) if row else None

def update_lead(lid: str, updates: Dict[str, Any]):
    now = datetime.utcnow().isoformat()
    updates = dict(updates)
    updates["updated_at"] = now
    updates["last_contact"] = now
    for f in LIST_FIELDS_LEAD:
        if f in updates and isinstance(updates[f], list):
            updates[f] = json.dumps(updates[f])
    clause = ", ".join(f"{k}=?" for k in updates)
    conn = _conn()
    conn.execute(f"UPDATE leads SET {clause} WHERE id=?", [*updates.values(), lid])
    conn.commit()
    conn.close()

def get_all_leads(limit: int = 200) -> List[Dict]:
    conn = _conn()
    rows = conn.execute("SELECT * FROM leads ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [_parse(dict(r), LIST_FIELDS_LEAD) for r in rows]

def delete_lead(lid: str):
    conn = _conn()
    conn.execute("DELETE FROM leads WHERE id=?", (lid,))
    conn.commit()
    conn.close()

def create_conversation(lead_id: str, channel: str = "chat") -> str:
    cid = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = _conn()
    conn.execute("INSERT INTO conversations (id,lead_id,channel,started_at) VALUES (?,?,?,?)",
                 (cid, lead_id, channel, now))
    conn.execute("UPDATE leads SET conversation_count=conversation_count+1 WHERE id=?", (lead_id,))
    conn.commit()
    conn.close()
    return cid

def update_conversation(cid: str, updates: Dict):
    updates = dict(updates)
    for f in LIST_FIELDS_CONV:
        if f in updates and isinstance(updates[f], list):
            updates[f] = json.dumps(updates[f])
    if "insights" in updates and isinstance(updates["insights"], dict):
        updates["insights"] = json.dumps(updates["insights"])
    clause = ", ".join(f"{k}=?" for k in updates)
    conn = _conn()
    conn.execute(f"UPDATE conversations SET {clause} WHERE id=?", [*updates.values(), cid])
    conn.commit()
    conn.close()

def get_conversation(cid: str) -> Optional[Dict]:
    conn = _conn()
    row = conn.execute("SELECT * FROM conversations WHERE id=?", (cid,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    for f in LIST_FIELDS_CONV:
        d[f] = json.loads(d.get(f) or "[]")
    if d.get("insights"):
        try:
            d["insights"] = json.loads(d["insights"])
        except:
            d["insights"] = {}
    return d

def get_lead_conversations(lead_id: str) -> List[Dict]:
    conn = _conn()
    rows = conn.execute("SELECT * FROM conversations WHERE lead_id=? ORDER BY started_at DESC", (lead_id,)).fetchall()
    conn.close()
    result = []
    for row in rows:
        d = dict(row)
        for f in LIST_FIELDS_CONV:
            d[f] = json.loads(d.get(f) or "[]")
        result.append(d)
    return result

def create_appointment(lead_id: str, data: Dict) -> str:
    aid = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = _conn()
    conn.execute("""INSERT INTO appointments (id,lead_id,title,scheduled_at,duration_minutes,
        location,status,property_address,notes,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (aid, lead_id, data.get("title","Property Viewing"), data.get("scheduled_at",""),
         data.get("duration_minutes",60), data.get("location","TBD"), data.get("status","CONFIRMED"),
         data.get("property_address",""), data.get("notes",""), now, now))
    conn.commit()
    conn.close()
    return aid

def update_appointment(aid: str, updates: Dict):
    updates = dict(updates)
    updates["updated_at"] = datetime.utcnow().isoformat()
    clause = ", ".join(f"{k}=?" for k in updates)
    conn = _conn()
    conn.execute(f"UPDATE appointments SET {clause} WHERE id=?", [*updates.values(), aid])
    conn.commit()
    conn.close()

def get_lead_appointments(lead_id: str) -> List[Dict]:
    conn = _conn()
    rows = conn.execute("SELECT * FROM appointments WHERE lead_id=? ORDER BY scheduled_at", (lead_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_appointments() -> List[Dict]:
    conn = _conn()
    rows = conn.execute("""
        SELECT a.*, l.name as lead_name FROM appointments a
        JOIN leads l ON a.lead_id=l.id ORDER BY a.scheduled_at DESC LIMIT 100
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def create_campaign(lead_id: str, data: Dict) -> str:
    cid = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = _conn()
    conn.execute("""INSERT INTO campaigns (id,lead_id,campaign_type,channel,status,subject,
        message_content,scheduled_at) VALUES (?,?,?,?,?,?,?,?)""",
        (cid, lead_id, data.get("campaign_type","nurture"), data.get("channel","email"),
         "PENDING", data.get("subject",""), data.get("message_content",""),
         data.get("scheduled_at", now)))
    conn.commit()
    conn.close()
    return cid

def update_campaign(cid: str, updates: Dict):
    clause = ", ".join(f"{k}=?" for k in updates)
    conn = _conn()
    conn.execute(f"UPDATE campaigns SET {clause} WHERE id=?", [*updates.values(), cid])
    conn.commit()
    conn.close()

def get_all_campaigns(limit: int = 100) -> List[Dict]:
    conn = _conn()
    rows = conn.execute("""
        SELECT c.*, l.name as lead_name FROM campaigns c
        JOIN leads l ON c.lead_id=l.id ORDER BY c.scheduled_at DESC LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def log_audit(data: Dict):
    conn = _conn()
    conn.execute("""INSERT INTO audit_logs (id,lead_id,conversation_id,action,agent_name,
        input_summary,output_summary,model_used,confidence_score,reasoning,timestamp)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (str(uuid.uuid4()), data.get("lead_id",""), data.get("conversation_id",""),
         data.get("action",""), data.get("agent_name",""),
         str(data.get("input_summary",""))[:500], str(data.get("output_summary",""))[:500],
         data.get("model_used",""), data.get("confidence_score",0.0),
         str(data.get("reasoning",""))[:1000], datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

def get_audit_logs(lead_id: str = None, limit: int = 100) -> List[Dict]:
    conn = _conn()
    if lead_id:
        rows = conn.execute("SELECT * FROM audit_logs WHERE lead_id=? ORDER BY timestamp DESC LIMIT ?",
                            (lead_id, limit)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_stats() -> Dict:
    conn = _conn()
    total = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    by_status = conn.execute("SELECT status, COUNT(*) cnt FROM leads GROUP BY status").fetchall()
    hot = conn.execute("SELECT COUNT(*) FROM leads WHERE lead_score>=70").fetchone()[0]
    warm = conn.execute("SELECT COUNT(*) FROM leads WHERE lead_score>=40 AND lead_score<70").fetchone()[0]
    cold = conn.execute("SELECT COUNT(*) FROM leads WHERE lead_score<40").fetchone()[0]
    appts = conn.execute("SELECT COUNT(*) FROM appointments WHERE status='CONFIRMED'").fetchone()[0]
    convs = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    campaigns_sent = conn.execute("SELECT COUNT(*) FROM campaigns WHERE status='SENT'").fetchone()[0]
    avg_score = conn.execute("SELECT AVG(lead_score) FROM leads WHERE lead_score > 0").fetchone()[0] or 0
    intent_dist = conn.execute("SELECT intent, COUNT(*) cnt FROM leads WHERE intent!='' GROUP BY intent").fetchall()
    conn.close()
    return {
        "total_leads": total,
        "by_status": {r["status"]: r["cnt"] for r in by_status},
        "hot_leads": hot, "warm_leads": warm, "cold_leads": cold,
        "appointments_confirmed": appts,
        "total_conversations": convs,
        "campaigns_sent": campaigns_sent,
        "avg_lead_score": round(avg_score, 1),
        "intent_distribution": {r["intent"]: r["cnt"] for r in intent_dist},
    }

# ========== NEW helper functions for users and properties ==========

# Public connection helper (alias for _conn)
def get_db_connection():
    return _conn()

def get_user(user_id: str) -> Optional[Dict]:
    conn = _conn()
    row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def get_property(prop_id: str) -> Optional[Dict]:
    conn = _conn()
    row = conn.execute("SELECT * FROM properties WHERE id=?", (prop_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def update_property(prop_id: str, updates: Dict):
    conn = _conn()
    clause = ", ".join(f"{k}=?" for k in updates)
    conn.execute(f"UPDATE properties SET {clause} WHERE id=?", [*updates.values(), prop_id])
    conn.commit()
    conn.close()

def get_properties_by_owner(owner_id: str) -> List[Dict]:
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM properties WHERE owner_id=? ORDER BY created_at DESC", (owner_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def create_property(owner_id: str, address: str, price: int = None, bedrooms: int = None,
                    bathrooms: float = None, sqft: int = None, description: str = None) -> str:
    pid = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = _conn()
    try:
        conn.execute("""
            INSERT INTO properties (id, owner_id, address, price, bedrooms, bathrooms, sqft, description, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (pid, owner_id, address, price, bedrooms, bathrooms, sqft, description, 'available', now, now))
        conn.commit()
        return pid
    finally:
        conn.close()

def create_user(email: str, name: str, role: str, phone: str = "") -> str:
    uid = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = _conn()
    conn.execute("""
        INSERT INTO users (id, email, name, role, phone, created_at, last_login)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (uid, email, name, role, phone, now, now))
    conn.commit()
    conn.close()
    return uid
