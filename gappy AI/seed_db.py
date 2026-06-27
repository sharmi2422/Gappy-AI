import database
import os
import sqlite3
import json

def seed_database():
    print("Resetting database schema...")
    database.init_db('schema.sql')
    
    print("Inserting seed meeting intelligence datasets...")
    
    # Meeting 1: Project Alpha Kickoff (Positive, High Priority)
    m1_title = "Project Alpha Kickoff"
    m1_transcript = (
        "John: Hello team! Welcome to the kickoff for Project Alpha. We need to define roles and deliverables.\n"
        "Sarah: I have already started drafting wireframes. I will finalize the user interface mocks and wireframes by Friday.\n"
        "Alex: Great! I can handle the backend. I will set up the dev environments and create the base API scaffolding.\n"
        "John: Perfect. I'll take care of database schemas and review connections. I should have that done by tomorrow.\n"
        "Sarah: Sounds like a solid plan. Are we agreed on Weekly Standups on Tuesday mornings?\n"
        "Alex: Yes, Tuesdays work for me.\n"
        "John: Perfect. Let's go with Flask and SQLite for our tech stack. Meeting adjourned!"
    )
    m1_summary = (
        "The Project Alpha kickoff meeting aligned the team on roles, deliverables, and architecture. "
        "Sarah was assigned to UI design, Alex to backend setup, and John to database schema design. "
        "The team finalized Flask and SQLite for their core technologies and established weekly syncs."
    )
    m1_decisions = [
        "Decided to adopt Flask and SQLite for backend storage simplicity.",
        "Confirmed weekly standups on Tuesday mornings."
    ]
    m1_actions = [
        {"item_text": "Finalize user interface mocks and wireframes", "assignee": "Sarah", "due_date": "2026-07-02"},
        {"item_text": "Set up dev environments and create base API scaffolding", "assignee": "Alex", "due_date": "2026-07-04"},
        {"item_text": "Establish database schemas and review connections", "assignee": "John", "due_date": "2026-06-26"}
    ]
    m1_risks = [
        {"type": "Timeline Risk", "severity": "Medium", "mitigation": "Coordinate early on mock details to absorb API integration delays."}
    ]
    m1_insights = {
        "takeaways": [
            "Aligned on Flask and SQLite tech stack.",
            "Established weekly check-ins on Tuesdays.",
            "Sarah to complete UI wireframe deliverables.",
            "Alex and John to establish the dev and database environments."
        ],
        "blockers": [],
        "effectiveness_score": 95
    }
    m1_email = f"""Subject: Outcomes & Next Steps: Project Alpha Kickoff

Hi Team,

Great sync today. Here is the summary of the core objective, decisions, and action items:

### Overview
{m1_summary}

### Key Decisions
- Adopted Flask and SQLite stack.
- Configured weekly stands on Tuesdays at 9 AM.

### Actions Checklist
- Sarah: Finalize wireframes (Due: 2026-07-02)
- Alex: Set up dev environments (Due: 2026-07-04)
- John: Review database connection schemas (Due: 2026-06-26)

Best,
Gappy Platform Assistant
"""

    m1_id = database.save_meeting(
        title=m1_title,
        meeting_date="2026-06-25",
        raw_transcript=m1_transcript,
        summary=m1_summary,
        sentiment_score="Positive",
        sentiment_explanation="The team showed strong alignment, constructive collaboration, and quick agreement on deliverables.",
        priority="High",
        action_items=m1_actions,
        decisions=m1_decisions,
        confidence_score=95,
        health_score=94,
        health_reasoning="Outstanding alignment with clear role definitions and structural consent. The team committed to deadlines with positive engagement.",
        risks_json=json.dumps(m1_risks),
        executive_insights_json=json.dumps(m1_insights),
        follow_up_email=m1_email
    )
    
    # Mark John's database schema task as Completed
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM action_items WHERE meeting_id = ? AND assignee = 'John'", (m1_id,))
    item = cursor.fetchone()
    if item:
        database.update_action_item_status(item['id'], 'Completed')
    conn.close()

    # Meeting 2: Security Architecture Review (Negative, High Priority)
    m2_title = "Security Architecture Review"
    m2_transcript = (
        "Alex: We have a major issue. Some API keys are being checked in as plain text in the repo.\n"
        "John: That is indeed a serious problem. We need to audit environment variables immediately.\n"
        "Alex: I can take that. I will audit env files and restrict database access parameters by tomorrow.\n"
        "John: Thanks, Alex. What about the API token encryption?\n"
        "Alex: We don't have encryption setup yet. It's a vulnerability.\n"
        "John: I will consult with the external security team on API token encryption keys. I will call them on Monday.\n"
        "Alex: Good idea. Let's make sure we enforce strict SSL on staging. We shouldn't use HTTP at all.\n"
        "John: Agreed. Meeting adjourned."
    )
    m2_summary = (
        "A security audit meeting was held to address plain text credentials. "
        "Alex identified vulnerabilities regarding API keys and took responsibility to audit env variables. "
        "John will consult with external advisors on encryption mechanisms. The team agreed on immediate SSL enforcement."
    )
    m2_decisions = [
        "Agreed to enforce strict SSL requirements on staging environments.",
        "Rejected any clear-text token caching in source code control."
    ]
    m2_actions = [
        {"item_text": "Audit env variables and restrict database access parameters", "assignee": "Alex", "due_date": "2026-06-27"},
        {"item_text": "Consult with security team on API token encryption keys", "assignee": "John", "due_date": "2026-06-29"}
    ]
    m2_risks = [
        {"type": "Operational Risk", "severity": "High", "mitigation": "Audit variables and rotate credentials immediately to resolve plain text leak."},
        {"type": "Communication Risk", "severity": "Medium", "mitigation": "Establish mandatory review checkpoints for git checking rules."}
    ]
    m2_insights = {
        "takeaways": [
            "Credentials leaked in repo require urgent rotation.",
            "Enforcing mandatory SSL on staging servers.",
            "John to research standard token encryption schemas."
        ],
        "blockers": [
            "Credentials currently stored as plain text.",
            "Vulnerable key access protocols."
        ],
        "effectiveness_score": 55
    }
    m2_email = f"""Subject: Urgent: Follow-up & Security Directives - Security Architecture Review

Hi Team,

Today's audit identified critical items requiring immediate resolution. Please coordinate execution of the items below.

### Overview
{m2_summary}

### Security Directives & Decisions
- SSL required on all staging profiles.
- Clear-text key commits strictly prohibited.

### Urgent Action items
- Alex: Audit variables and restrict DB parameters (Due: 2026-06-27)
- John: Call security advisor on API encryption keys (Due: 2026-06-29)

Best,
Gappy Platform Assistant
"""

    database.save_meeting(
        title=m2_title,
        meeting_date="2026-06-26",
        raw_transcript=m2_transcript,
        summary=m2_summary,
        sentiment_score="Negative",
        sentiment_explanation="The conversation focused heavily on identified security risks, vulnerabilities, and clear-text leaks.",
        priority="High",
        action_items=m2_actions,
        decisions=m2_decisions,
        confidence_score=92,
        health_score=52,
        health_reasoning="Critical security vulnerabilities have reduced meeting health. While action steps are assigned, unresolved key leaks pose risks.",
        risks_json=json.dumps(m2_risks),
        executive_insights_json=json.dumps(m2_insights),
        follow_up_email=m2_email
    )

    # Meeting 3: Marketing Campaign Brainstorm (Neutral, Low Priority)
    m3_title = "Marketing Campaign Brainstorm"
    m3_transcript = (
        "Emily: Let's brainstorm ideas for our landing page launch campaign. We need blogs and banners.\n"
        "Sarah: I can coordinate design resources for newsletter email banners. I'll need about a week.\n"
        "Emily: Great. I will draft social media post templates for the landing launch by next Tuesday.\n"
        "Sarah: Do we need a custom logo variant for the banners, or should we use the standard style?\n"
        "Emily: Let's stick with standard logo styles to keep brand consistency.\n"
        "Sarah: Perfect. That keeps it simple."
    )
    m3_summary = (
        "The marketing team discussed preparatory assets for the product landing page launch. "
        "Emily and Sarah took assignments to draft social templates and coordinate graphics respectively. "
        "Brand styling questions were resolved in favor of standard assets."
    )
    m3_decisions = [
        "Agreed to use standard logo styles on promotional layouts."
    ]
    m3_actions = [
        {"item_text": "Draft social media post templates for landing launch", "assignee": "Emily", "due_date": "2026-07-02"},
        {"item_text": "Coordinate design resources for newsletter email banners", "assignee": "Sarah", "due_date": "2026-07-03"}
    ]
    m3_risks = [
        {"type": "Timeline Risk", "severity": "Low", "mitigation": " Sarah to keep timeline check to prevent newsletter delays."}
    ]
    m3_insights = {
        "takeaways": [
            "Coordinating visual templates and banners for page launch.",
            "Approved standard brand assets for newsletter campaign."
        ],
        "blockers": [],
        "effectiveness_score": 82
    }
    m3_email = f"""Subject: Outcomes: Marketing Campaign Brainstorm

Hi Team,

Here is the update from today's branding and launch review.

### Summary
{m3_summary}

### Finalized decisions
- Standard logo variants selected for brand uniformity.

### Actions
- Emily: Draft social media templates (Due: 2026-07-02)
- Sarah: Coordinate newsletter banner graphics (Due: 2026-07-03)

Best,
Gappy Platform Assistant
"""

    database.save_meeting(
        title=m3_title,
        meeting_date="2026-06-27",
        raw_transcript=m3_transcript,
        summary=m3_summary,
        sentiment_score="Neutral",
        sentiment_explanation="A standard operational brainstorming session focused on asset planning with cooperative task splits.",
        priority="Low",
        action_items=m3_actions,
        decisions=m3_decisions,
        confidence_score=88,
        health_score=80,
        health_reasoning="Normal collaborative brainstorm. Simple tasks allocated cleanly with standard timeline targets.",
        risks_json=json.dumps(m3_risks),
        executive_insights_json=json.dumps(m3_insights),
        follow_up_email=m3_email
    )

    print("Database seeding completed successfully.")

if __name__ == '__main__':
    seed_database()
