-- Database Schema for Meeting Intelligence Platform

-- Drop tables if they exist to allow clean resets
DROP TABLE IF EXISTS assistant_chats;
DROP TABLE IF EXISTS decisions;
DROP TABLE IF EXISTS action_items;
DROP TABLE IF EXISTS meetings;

-- Meetings table storing metadata, overall intelligence, and metrics
CREATE TABLE meetings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    meeting_date TEXT NOT NULL, -- Stored as ISO8601 string (e.g. YYYY-MM-DD)
    raw_transcript TEXT NOT NULL,
    summary TEXT,
    sentiment_score TEXT, -- 'Positive', 'Neutral', 'Negative'
    sentiment_explanation TEXT,
    priority TEXT, -- 'High', 'Medium', 'Low'
    confidence_score INTEGER DEFAULT 0,
    health_score INTEGER DEFAULT 0,
    health_reasoning TEXT, -- reasoning behind the score
    risks_json TEXT, -- JSON list of detected risks (type, severity, mitigation)
    executive_insights_json TEXT, -- JSON object containing takeaways and blockers
    follow_up_email TEXT, -- AI-generated follow-up email draft
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Action items extracted from the meetings
CREATE TABLE action_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL,
    item_text TEXT NOT NULL,
    assignee TEXT, -- Person responsible, or 'Unassigned'
    due_date TEXT, -- Stored as text (e.g. YYYY-MM-DD or custom string)
    status TEXT DEFAULT 'Pending', -- 'Pending', 'Completed'
    FOREIGN KEY (meeting_id) REFERENCES meetings (id) ON DELETE CASCADE
);

-- Key decisions made during the meetings
CREATE TABLE decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL,
    decision_text TEXT NOT NULL,
    FOREIGN KEY (meeting_id) REFERENCES meetings (id) ON DELETE CASCADE
);

-- Persistent assistant conversation logs for each meeting
CREATE TABLE assistant_chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL,
    role TEXT NOT NULL, -- 'user' or 'assistant'
    message TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (meeting_id) REFERENCES meetings (id) ON DELETE CASCADE
);
