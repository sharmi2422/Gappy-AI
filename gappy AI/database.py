import sqlite3
import os
import json
from flask import g

DATABASE = os.environ.get('DATABASE_PATH', 'meetings.db')

def get_db_connection():
    """Returns a new SQLite connection with dict-like row parsing."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(schema_path='schema.sql'):
    """Initializes the database schema using the schema.sql file."""
    conn = get_db_connection()
    with open(schema_path, mode='r', encoding='utf-8') as f:
        conn.cursor().executescript(f.read())
    conn.commit()
    conn.close()

def save_meeting(title, meeting_date, raw_transcript, summary, sentiment_score, sentiment_explanation, priority, action_items, decisions, confidence_score=0, health_score=0, health_reasoning=None, risks_json=None, executive_insights_json=None, follow_up_email=None):
    """
    Saves meeting analysis details including advanced enterprise metrics.
    - action_items: list of dicts with {'item_text': str, 'assignee': str, 'due_date': str}
    - decisions: list of strings
    - confidence_score: int
    - health_score: int
    - health_reasoning: str
    - risks_json: str (JSON-serialized list of risks)
    - executive_insights_json: str (JSON-serialized insights)
    - follow_up_email: str
    Returns the inserted meeting ID.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Insert meeting
        cursor.execute(
            """
            INSERT INTO meetings (title, meeting_date, raw_transcript, summary, sentiment_score, sentiment_explanation, priority, confidence_score, health_score, health_reasoning, risks_json, executive_insights_json, follow_up_email)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (title, meeting_date, raw_transcript, summary, sentiment_score, sentiment_explanation, priority, confidence_score, health_score, health_reasoning, risks_json, executive_insights_json, follow_up_email)
        )
        meeting_id = cursor.lastrowid

        # Insert action items
        for item in action_items:
            cursor.execute(
                """
                INSERT INTO action_items (meeting_id, item_text, assignee, due_date, status)
                VALUES (?, ?, ?, ?, 'Pending')
                """,
                (meeting_id, item['item_text'], item.get('assignee', 'Unassigned'), item.get('due_date', ''))
            )

        # Insert decisions
        for decision in decisions:
            cursor.execute(
                """
                INSERT INTO decisions (meeting_id, decision_text)
                VALUES (?, ?)
                """,
                (meeting_id, decision)
            )

        conn.commit()
        return meeting_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_all_meetings():
    """Returns all meetings sorted by date descending."""
    conn = get_db_connection()
    meetings = conn.execute("SELECT * FROM meetings ORDER BY meeting_date DESC, created_at DESC").fetchall()
    conn.close()
    return meetings

def get_meeting_by_id(meeting_id):
    """Returns meeting metadata and its raw transcript for a given meeting ID."""
    conn = get_db_connection()
    meeting = conn.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,)).fetchone()
    conn.close()
    return meeting

def get_action_items_for_meeting(meeting_id):
    """Returns all action items for a given meeting."""
    conn = get_db_connection()
    items = conn.execute("SELECT * FROM action_items WHERE meeting_id = ?", (meeting_id,)).fetchall()
    conn.close()
    return items

def get_decisions_for_meeting(meeting_id):
    """Returns all decisions for a given meeting."""
    conn = get_db_connection()
    decisions = conn.execute("SELECT * FROM decisions WHERE meeting_id = ?", (meeting_id,)).fetchall()
    conn.close()
    return decisions

def update_action_item_status(action_item_id, status):
    """Updates the status of a specific action item (e.g. Completed or Pending)."""
    conn = get_db_connection()
    conn.execute("UPDATE action_items SET status = ? WHERE id = ?", (status, action_item_id))
    conn.commit()
    conn.close()

def get_all_decisions():
    """Returns all decisions across all meetings for the Decision Log."""
    conn = get_db_connection()
    decisions = conn.execute(
        """
        SELECT d.id, d.decision_text, m.id as meeting_id, m.title as meeting_title, m.meeting_date 
        FROM decisions d 
        JOIN meetings m ON d.meeting_id = m.id 
        ORDER BY m.meeting_date DESC, d.id DESC
        """
    ).fetchall()
    conn.close()
    return decisions

def save_chat_message(meeting_id, role, message):
    """Saves an assistant conversation message."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO assistant_chats (meeting_id, role, message) VALUES (?, ?, ?)",
            (meeting_id, role, message)
        )
        conn.commit()
    finally:
        conn.close()

def get_chat_history(meeting_id):
    """Retrieves full conversation logs for a given meeting ID."""
    conn = get_db_connection()
    chats = conn.execute(
        "SELECT role, message, created_at FROM assistant_chats WHERE meeting_id = ? ORDER BY created_at ASC",
        (meeting_id,)
    ).fetchall()
    conn.close()
    return chats

def get_dashboard_statistics():
    """Computes overall statistics and aggregated metrics for the dashboard."""
    conn = get_db_connection()
    stats = {}
    
    # Total meetings
    stats['total_meetings'] = conn.execute("SELECT COUNT(*) FROM meetings").fetchone()[0]
    
    # Action item completions
    stats['total_action_items'] = conn.execute("SELECT COUNT(*) FROM action_items").fetchone()[0]
    stats['pending_action_items'] = conn.execute("SELECT COUNT(*) FROM action_items WHERE status = 'Pending'").fetchone()[0]
    stats['completed_action_items'] = conn.execute("SELECT COUNT(*) FROM action_items WHERE status = 'Completed'").fetchone()[0]
    
    # Sentiment distribution
    sentiment_rows = conn.execute("SELECT sentiment_score, COUNT(*) as cnt FROM meetings GROUP BY sentiment_score").fetchall()
    stats['sentiment_counts'] = {'Positive': 0, 'Neutral': 0, 'Negative': 0}
    for row in sentiment_rows:
        score = row['sentiment_score']
        if score in stats['sentiment_counts']:
            stats['sentiment_counts'][score] = row['cnt']
            
    # Priority distribution
    priority_rows = conn.execute("SELECT priority, COUNT(*) as cnt FROM meetings GROUP BY priority").fetchall()
    stats['priority_counts'] = {'High': 0, 'Medium': 0, 'Low': 0}
    for row in priority_rows:
        prio = row['priority']
        if prio in stats['priority_counts']:
            stats['priority_counts'][prio] = row['cnt']

    # Get recent meetings
    recent = conn.execute("SELECT * FROM meetings ORDER BY meeting_date DESC, created_at DESC LIMIT 5").fetchall()
    stats['recent_meetings'] = recent

    # --- SaaS Metric Extensions ---
    
    # 1. Average Health Score
    avg_health_row = conn.execute("SELECT AVG(health_score) FROM meetings").fetchone()
    stats['avg_health_score'] = round(avg_health_row[0]) if avg_health_row and avg_health_row[0] is not None else 0
    
    # 2. Average Effectiveness Score
    # We can extract effectiveness_score from executive_insights_json. Let's do this programmatically by fetching all meetings.
    meetings_data = conn.execute("SELECT health_score, risks_json, executive_insights_json, meeting_date, title FROM meetings ORDER BY meeting_date ASC").fetchall()
    
    total_effectiveness = 0
    meetings_with_insights = 0
    health_history = []
    effectiveness_history = []
    meeting_dates = []
    
    # Risk aggregation
    risk_types = {'Timeline Risk': 0, 'Budget Risk': 0, 'Communication Risk': 0, 'Resource Risk': 0, 'Operational Risk': 0}
    high_severity_risks = 0
    total_risks = 0
    
    # Blockers aggregation
    recent_blockers = []
    recent_decisions = conn.execute(
        "SELECT d.decision_text, m.title FROM decisions d JOIN meetings m ON d.meeting_id = m.id ORDER BY m.meeting_date DESC, d.id DESC LIMIT 4"
    ).fetchall()

    for m in meetings_data:
        health_history.append(m['health_score'])
        meeting_dates.append(m['title'])
        
        # Parse executive insights JSON
        eff_score = m['health_score'] # fallback
        if m['executive_insights_json']:
            try:
                insights = json.loads(m['executive_insights_json'])
                if isinstance(insights, dict):
                    eff_score = insights.get('effectiveness_score', m['health_score'])
                    blockers = insights.get('blockers', [])
                    for b in blockers:
                        if len(recent_blockers) < 5:
                            recent_blockers.append({"text": b, "meeting_title": m['title']})
            except Exception:
                pass
        
        total_effectiveness += eff_score
        meetings_with_insights += 1
        effectiveness_history.append(eff_score)
        
        # Parse risks JSON
        if m['risks_json']:
            try:
                risks = json.loads(m['risks_json'])
                if isinstance(risks, list):
                    for r in risks:
                        r_type = r.get('type')
                        if r_type in risk_types:
                            risk_types[r_type] += 1
                        total_risks += 1
                        if r.get('severity') == 'High':
                            high_severity_risks += 1
            except Exception:
                pass
                
    stats['avg_effectiveness_score'] = round(total_effectiveness / meetings_with_insights) if meetings_with_insights > 0 else 0
    stats['total_risks_count'] = total_risks
    stats['high_severity_risks_count'] = high_severity_risks
    stats['risk_distribution'] = risk_types
    stats['health_history'] = health_history
    stats['effectiveness_history'] = effectiveness_history
    stats['meeting_dates'] = meeting_dates
    stats['recent_blockers'] = recent_blockers
    stats['recent_decisions_list'] = [{"text": rd['decision_text'], "meeting_title": rd['title']} for rd in recent_decisions]
    
    conn.close()
    return stats
