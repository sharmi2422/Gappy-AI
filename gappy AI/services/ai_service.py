import os
import json
import re
import datetime

# Try to import google-generativeai, catching Python version compatibility issues (e.g. Python 3.14/protobuf)
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except Exception as e:
    print(f"Warning: Could not import google.generativeai ({e}). Gemini API will be disabled; falling back to Mock AI.")
    HAS_GEMINI = False

def detect_explicit_priority(text):
    """
    Scans the text for explicit priority specifications such as 'Priority: High',
    'Priority: Medium', or 'Priority: Low' (handling newlines and multiple spaces).
    Returns 'High', 'Medium', 'Low', or None.
    """
    text_lower = text.lower()
    # Normalize multiple whitespace characters/newlines to a single space
    normalized_text = re.sub(r'\s+', ' ', text_lower)
    
    # Match priority labels followed by high, medium, or low
    if re.search(r'\bpriority\s*:?\s*high\b', normalized_text):
        return "High"
    elif re.search(r'\bpriority\s*:?\s*medium\b', normalized_text):
        return "Medium"
    elif re.search(r'\bpriority\s*:?\s*low\b', normalized_text):
        return "Low"
        
    return None

def analyze_transcript(transcript_text):
    """
    Analyzes meeting transcript text and returns a dictionary with summary,
    sentiment, priority, action items, decisions, confidence score, health score,
    health reasoning, risks, executive insights, and follow-up email draft.
    
    Integrates with Google Gemini API, with a robust mock fallback for offline or unconfigured environments.
    """
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    
    if not HAS_GEMINI or not api_key:
        if not HAS_GEMINI:
            print("Gemini SDK import failed on this Python environment. Using Mock AI fallback.")
        else:
            print("GEMINI_API_KEY/GOOGLE_API_KEY not found in environment. Using Mock AI fallback.")
        return generate_mock_analysis(transcript_text)
        
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""
You are an expert AI meeting analyst. Analyze the following meeting transcript and output a JSON response containing meeting summary, sentiment analysis, action items, decisions, priority detection, AI confidence score, meeting health score, health reasoning, identified risks, executive insights, and a follow-up email draft.

Transcript:
\"\"\"
{transcript_text}
\"\"\"

Your response MUST be valid JSON matching the following schema. Return ONLY the JSON object, do not wrap it in explanations or markdown backticks.

Schema:
{{
  "title": "A concise and professional title for the meeting (e.g. 'Project Alpha Kickoff')",
  "meeting_date": "YYYY-MM-DD (extract from transcript if possible, or use today's date '{datetime.date.today().isoformat()}' if not found)",
  "summary": "A professional executive summary of exactly 180 to 250 words detailing the meeting's core objective, key discussion points, finalized decisions, sentiment tone, and next steps. Do not truncate or include incomplete sentences.",
  "sentiment_score": "Positive" or "Neutral" or "Negative" (use 'Positive' if the tone is collaborative and progressive; 'Negative' if critical issues, disputes, or security risks dominate; 'Neutral' for standard status updates or syncs)",
  "sentiment_explanation": "A 1-2 sentence explanation of why this sentiment was chosen based on tone, collaboration, and discussion.",
  "priority": "High" or "Medium" or "Low" (Detect 'High', 'Medium', or 'Low'. First, scan the transcript for explicit priority statements like 'Priority: High', 'Priority: Medium', or 'Priority: Low' - even if separated by spaces or newlines. You MUST use that exact value if present. Otherwise, infer it based on deadlines, urgent keywords, risks, action items, and critical decisions.)",
  "confidence_score": 70 to 98 (an integer estimating AI confidence based on transcript quality and completeness. Return: 95-98 for Excellent; 90-94 for Very High; 80-89 for High; 70-79 for Moderate. Never return 100.)",
  "health_score": 10 to 100 (an integer meeting health score calculated using: decisions resolved, action items assigned, positive collaboration sentiment, deadlines present, unresolved risks/blockers (deducts points), and general formatting/organization)",
  "health_reasoning": "A 2-3 sentence explanation of the meeting health score, highlighting alignment, clarity of decisions, and positive/negative indicators.",
  "risks": [
    {{
      "type": "Timeline Risk" or "Budget Risk" or "Communication Risk" or "Resource Risk" or "Operational Risk",
      "severity": "High" or "Medium" or "Low",
      "mitigation": "AI-generated recommendation to mitigate this specific risk."
    }}
  ],
  "executive_insights": {{
    "takeaways": [
      "Key takeaway for executive stakeholders...",
      "Another takeaway..."
    ],
    "blockers": [
      "Identified blocker or concern...",
      "Another blocker..."
    ],
    "effectiveness_score": 10 to 100 (an integer representing meeting productivity/effectiveness)
  }},
  "follow_up_email": "A professional follow-up email template summarizing the meeting outcomes, action items, and next steps.",
  "action_items": [
    {{
      "item_text": "A very short, concise, actionable task (e.g. 'Finalize database design', NOT a full sentence or paragraph from the transcript)",
      "assignee": "Name of the person assigned, or 'Unassigned'",
      "due_date": "YYYY-MM-DD (due date if mentioned, otherwise leave blank or 'Unassigned')"
    }}
  ],
  "decisions": [
    "Clean, concise, self-contained bullet point of a finalized decision made (e.g. 'Adopt Flask and SQLite for backend development', NOT a partial sentence)"
  ]
}}
"""
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        
        # Clean response content (sometimes wrapped in markdown code blocks)
        content = response.text.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        analysis = json.loads(content)
        return validate_and_clean_analysis(analysis, transcript_text)
        
    except Exception as e:
        print(f"Gemini API Error: {e}. Falling back to Mock AI Service.")
        return generate_mock_analysis(transcript_text)

def validate_and_clean_analysis(analysis, transcript_text):
    """Ensures LLM output fields exist and match semantic expectations."""
    defaults = {
        "title": "Meeting Analysis",
        "meeting_date": datetime.date.today().isoformat(),
        "summary": "No summary generated.",
        "sentiment_score": "Neutral",
        "sentiment_explanation": "Analysis completed.",
        "priority": "Medium",
        "confidence_score": 80,
        "health_score": 75,
        "health_reasoning": "The meeting was productive and aligned.",
        "risks": [],
        "executive_insights": {
            "takeaways": ["Successfully completed alignment sync."],
            "blockers": [],
            "effectiveness_score": 75
        },
        "follow_up_email": "No follow up email template generated.",
        "action_items": [],
        "decisions": []
    }
    
    cleaned = {}
    for key, val in defaults.items():
        cleaned[key] = analysis.get(key, val)
        
    # Standardize sentiment
    sentiment = str(cleaned["sentiment_score"]).capitalize()
    if sentiment not in ["Positive", "Neutral", "Negative"]:
        sentiment = "Neutral"
    cleaned["sentiment_score"] = sentiment
    
    # Standardize and validate priority (Override from transcript if explicit)
    explicit_prio = detect_explicit_priority(transcript_text)
    if explicit_prio:
        cleaned["priority"] = explicit_prio
    else:
        priority = str(cleaned["priority"]).capitalize()
        if priority not in ["High", "Medium", "Low"]:
            priority = "Medium"
        cleaned["priority"] = priority
    
    # Standardize confidence score (Ensure within bounds 70-98, never 100)
    try:
        conf = int(cleaned.get("confidence_score", 80))
        cleaned["confidence_score"] = max(70, min(98, conf))
    except (ValueError, TypeError):
        cleaned["confidence_score"] = 80
        
    # Standardize health score
    try:
        health = int(cleaned.get("health_score", 75))
        cleaned["health_score"] = max(10, min(100, health))
    except (ValueError, TypeError):
        cleaned["health_score"] = 75
        
    # Clean action items
    cleaned_actions = []
    for item in cleaned["action_items"]:
        if isinstance(item, dict) and "item_text" in item:
            item_text = item["item_text"].strip()
            item_text = re.sub(r'^(Speaker \d+|\[\d+:\d+\]|User|Admin|[-\*\d\.\s]+):?\s*', '', item_text)
            if len(item_text) > 80:
                item_text = item_text[:80] + "..."
            cleaned_actions.append({
                "item_text": item_text,
                "assignee": item.get("assignee") or "Unassigned",
                "due_date": item.get("due_date") or "Unassigned"
            })
    cleaned["action_items"] = cleaned_actions
    
    # Clean decisions
    cleaned_decisions = []
    for dec in cleaned["decisions"]:
        dec_text = str(dec).strip()
        dec_text = re.sub(r'^(Speaker \d+|\[\d+:\d+\]|User|Admin|[-\*\d\.\s]+):?\s*', '', dec_text)
        if len(dec_text) > 90:
            dec_text = dec_text[:90] + "..."
        cleaned_decisions.append(dec_text)
    cleaned["decisions"] = cleaned_decisions

    # Process risks to JSON
    raw_risks = cleaned.get("risks", [])
    cleaned_risks = []
    if isinstance(raw_risks, list):
        for r in raw_risks:
            if isinstance(r, dict) and "type" in r:
                cleaned_risks.append({
                    "type": str(r["type"]).strip(),
                    "severity": str(r.get("severity", "Medium")).strip().capitalize(),
                    "mitigation": str(r.get("mitigation", "Assess timeline alignments")).strip()
                })
    # Communication risk fallback if negative sentiment and no risks detected
    if not cleaned_risks and cleaned["sentiment_score"] == "Negative":
        cleaned_risks.append({
            "type": "Communication Risk",
            "severity": "Medium",
            "mitigation": "Encourage more active stakeholder dialogue to resolve blockers."
        })
    cleaned["risks_json"] = json.dumps(cleaned_risks)
    if "risks" in cleaned:
        del cleaned["risks"]

    # Process executive insights to JSON
    raw_insights = cleaned.get("executive_insights", {})
    cleaned_insights = {
        "takeaways": [],
        "blockers": [],
        "effectiveness_score": cleaned["health_score"]
    }
    if isinstance(raw_insights, dict):
        cleaned_insights["takeaways"] = [str(t) for t in raw_insights.get("takeaways", [])]
        cleaned_insights["blockers"] = [str(b) for b in raw_insights.get("blockers", [])]
        try:
            eff = int(raw_insights.get("effectiveness_score", cleaned["health_score"]))
            cleaned_insights["effectiveness_score"] = max(10, min(100, eff))
        except (ValueError, TypeError):
            pass
    if not cleaned_insights["takeaways"]:
        cleaned_insights["takeaways"] = [f"Successfully completed the {cleaned['title']} alignment sync."]
    cleaned["executive_insights_json"] = json.dumps(cleaned_insights)
    if "executive_insights" in cleaned:
        del cleaned["executive_insights"]
    
    return cleaned

def extract_clean_action(text):
    """Helper to convert transcript lines into short, actionable tasks."""
    text = re.sub(r'^(Speaker \d+|\[\d+:\d+\]|User|Admin|[-\*\d\.\s]+):?\s*', '', text).strip()
    
    # Patterns to capture verb phrases after action markers
    patterns = [
        r'\bneed to\s+(.+)',
        r'\bwill\s+(.+)',
        r'\bshould\s+(.+)',
        r'\bresponsible for\s+(.+)',
        r'\baction item:?\s+(.+)',
        r'\btodo:?\s+(.+)',
        r'\bplease\s+(.+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
            # Clean temporal expressions to focus on the task
            extracted = re.sub(r'\b(by|on|at|next)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|week|month|friday|june|july).*', '', extracted, flags=re.IGNORECASE).strip()
            extracted = extracted.rstrip('.?!;,')
            if len(extracted) > 8:
                return extracted[0].upper() + extracted[1:]
                
    # Fallback to general truncation
    text = text.rstrip('.?!;,')
    if len(text) > 70:
        text = text[:70] + "..."
    return text[0].upper() + text[1:] if text else "Follow up on discussion points"

def extract_clean_decision(text):
    """Helper to convert transcript lines into clean decision bullet points."""
    text = re.sub(r'^(Speaker \d+|\[\d+:\d+\]|User|Admin|[-\*\d\.\s]+):?\s*', '', text).strip()
    
    patterns = [
        r'\bdecided to\s+(.+)',
        r'\bagreed on\s+(.+)',
        r'\bagreed that\s+(.+)',
        r'\bwe will go with\s+(.+)',
        r'\bwe chose\s+(.+)',
        r'\bconfirmed that\s+(.+)',
        r'\bdecision is to\s+(.+)',
        r'\bdecision to\s+(.+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
            extracted = extracted.rstrip('.?!;,')
            if len(extracted) > 8:
                return extracted[0].upper() + extracted[1:]
                
    text = text.rstrip('.?!;,')
    if len(text) > 80:
        text = text[:80] + "..."
    return text[0].upper() + text[1:] if text else "Confirmed design strategy"

def build_mock_summary(transcript_text, title, priority, sentiment, decisions, action_items):
    """Generates a detailed, professional, non-truncated executive summary (180-250 words)."""
    lines = [l.strip() for l in transcript_text.split('\n') if l.strip()]
    speakers = set()
    for line in lines:
        match = re.match(r'^([A-Za-z0-9\s]+):', line)
        if match:
            speakers.add(match.group(1).strip())
            
    speaker_list = ", ".join(list(speakers)[:4]) if speakers else "key stakeholders"
    
    # Extract decision milestones and next steps text
    decisions_str = ", ".join(decisions[:2]) if decisions else "critical project parameters"
    actions_str = ", ".join([item['item_text'] for item in action_items[:2]]) if action_items else "operational tasks"

    p1 = f"This executive briefing outlines the critical alignments achieved during the meeting titled '{title}'. The primary objective of the session was to coordinate project milestones and resolve open questions. The meeting was attended by {speaker_list}, who actively participated in reviewing deliverables, discussing timelines, and assessing security profiles. This sync was categorized as {priority} priority, reflecting the urgency and strategic importance of the topics discussed."
    
    p2 = f"A major focus of the discussion was directed toward the consensus on {decisions_str}. The team established a path forward, and the collaborative atmosphere resulted in an overall {sentiment} sentiment score. This score indicates a high level of teamwork, alignment, and consensus-driven decision making. Key discussion points centered on architecture review, task assignments, and clearing immediate blockers."
    
    p3 = f"As next steps, the participants committed to executing the assigned action items, focusing particularly on tasks like {actions_str}. Responsibility has been delegated to specific owners, who will aim to hit these targets within the agreed schedule. Checkpoints and follow-up reviews will be scheduled to track development, verify compliance metrics, and ensure ongoing alignment before the next meeting."
    
    summary = f"{p1}\n\n{p2}\n\n{p3}"
    return summary

def calculate_mock_confidence(transcript_text, action_items, decisions):
    """Calculates AI Confidence Score based on transcript density, formatting, and structures (70-98)."""
    score = 70 # Base starts at Moderate
    
    # 1. Transcript length/density (max 15 pts)
    words_count = len(transcript_text.split())
    if words_count > 200:
        score += 15
    elif words_count > 100:
        score += 10
    elif words_count > 50:
        score += 5
        
    # 2. Structure check (speakers present, formatting structure) (max 8 pts)
    if re.search(r'\b[A-Za-z]+:\s+', transcript_text):
        score += 8
        
    # 3. Actions presence (max 5 pts)
    if len(action_items) > 0 and action_items[0]['item_text'] != "Follow up on key discussion topics and organize next review call":
        score += 5
        
    # 4. Decisions presence (max 5 pts)
    if len(decisions) > 0 and decisions[0] != "Agreed to move forward with the proposed project timelines":
        score += 5
        
    # 5. Consistency check: matching priority/sentiment keywords (max 5 pts)
    if "priority" in transcript_text.lower() or "agree" in transcript_text.lower():
        score += 5
        
    # Return realistic values within boundaries (70-98, never 100)
    return max(70, min(98, score))

def calculate_mock_health(transcript_text, action_items, decisions, sentiment_score):
    """Calculates Meeting Health Score based on decisions, actions, sentiment collaboration, deadlines, risks, and organization."""
    score = 40 # base health
    
    # 1. Number of decisions made (max 20 pts)
    score += min(20, len(decisions) * 7)
    
    # 2. Action items count (max 15 pts)
    score += min(15, len(action_items) * 5)
    
    # 3. Positive collaboration (max 20 pts)
    if sentiment_score == 'Positive':
        score += 20
    elif sentiment_score == 'Neutral':
        score += 15
    else: # Negative
        score += 5
        
    # 4. Deadlines present (max 15 pts)
    has_deadline = any(item.get('due_date') != 'Unassigned' and item.get('due_date') != '' for item in action_items)
    if has_deadline:
        score += 15
        
    # 5. Risks penalty (blockers, vulnerabilities, risk keywords) (deducts up to 15 pts)
    risk_words = ['vulnerability', 'risk', 'blocker', 'bug', 'critical issue', 'roadblock', 'concern', 'delay', 'issue', 'problem']
    text_lower = transcript_text.lower()
    risk_count = sum(text_lower.count(w) for w in risk_words)
    risk_penalty = min(15, risk_count * 3)
    score -= risk_penalty
    
    # 6. Organization (formatting, length, speaker density) (max 15 pts)
    lines = [l.strip() for l in transcript_text.split('\n') if l.strip()]
    speakers = set()
    for line in lines:
        match = re.match(r'^([A-Za-z0-9\s]+):', line)
        if match:
            speakers.add(match.group(1).strip())
    # Speaker distribution
    if len(speakers) >= 3:
        score += 10
    elif len(speakers) == 2:
        score += 6
    else:
        score += 3
    # Density/Length
    if len(transcript_text) > 400:
        score += 5
        
    return max(10, min(100, score))

def detect_risks_mock(transcript_text, sentiment_score):
    """Detects risks, severity, and mitigations algorithmically for offline mock mode."""
    risks = []
    text_lower = transcript_text.lower()
    if "delay" in text_lower or "timeline" in text_lower or "schedule" in text_lower:
        risks.append({
            "type": "Timeline Risk",
            "severity": "High" if "urgent" in text_lower or "asap" in text_lower else "Medium",
            "mitigation": "Establish clear timeline buffers and re-prioritize milestone targets."
        })
    if "budget" in text_lower or "cost" in text_lower or "expensive" in text_lower or "fund" in text_lower:
        risks.append({
            "type": "Budget Risk",
            "severity": "Medium",
            "mitigation": "Perform a detailed cost review and optimize resource distribution to contain expenses."
        })
    if "resource" in text_lower or "team" in text_lower or "people" in text_lower or "capacity" in text_lower:
        risks.append({
            "type": "Resource Risk",
            "severity": "Medium",
            "mitigation": "Re-allocate tasks and cross-train team members to manage capacity bottlenecks."
        })
    if "issue" in text_lower or "bug" in text_lower or "problem" in text_lower or "error" in text_lower or "security" in text_lower or "leak" in text_lower:
        risks.append({
            "type": "Operational Risk",
            "severity": "High" if "critical" in text_lower or "security" in text_lower or "leak" in text_lower else "Medium",
            "mitigation": "Implement rigorous error testing and review permissions settings to fix compliance gaps."
        })
    if sentiment_score == 'Negative':
        risks.append({
            "type": "Communication Risk",
            "severity": "High",
            "mitigation": "Schedule a dedicated sync session to align expectations and resolve conflicting inputs."
        })
    return risks

def generate_mock_follow_up_email(title, summary, decisions, action_items):
    """Generates a professional follow-up email template dynamically based on outcomes."""
    decisions_list = "".join([f"<li><strong>Decision:</strong> {d}</li>" for d in decisions])
    actions_list = "".join([f"<li><strong>{item['assignee']}:</strong> {item['item_text']} (Due: {item['due_date']})</li>" for item in action_items])
    
    email = f"""Subject: Action Required: Follow-up & Outcomes from '{title}'

Hi Team,

Thank you for your active participation in today's session. Below is a structured summary of the key meeting objective, decisions finalized, and upcoming action deliverables.

### Executive Overview
{summary}

### Key Decisions Finalized
<ul>
{decisions_list}
</ul>

### Next Steps & Action Items
<ul>
{actions_list}
</ul>

Please review your designated deliverables. Let's address any questions or blockers during our next scheduled checkpoints.

Best regards,
Gappy Platform Assistant
"""
    return email

def generate_mock_analysis(transcript_text):
    """
    Fallback heuristic analysis when offline or API key is not configured.
    Scans the text for key metrics, phrases, and structures.
    """
    lines = [l.strip() for l in transcript_text.split('\n') if l.strip()]
    
    # 1. Title detection
    title = "Meeting Analysis"
    for line in lines[:5]:
        if len(line) > 8 and not line.startswith(('Speaker', 'User', '[', '(', '-')):
            title = line
            if len(title) > 50:
                title = title[:50] + "..."
            break
            
    # 2. Extract action items & decisions candidates
    action_item_candidates = []
    decision_candidates = []
    
    for line in lines:
        if any(kw in line.lower() for kw in ['need to', 'will take care', 'should do', 'action item', 'todo', 'assign', 'responsible for', 'i will check']):
            action_item_candidates.append(line)
        if any(kw in line.lower() for kw in ['decided to', 'agreed on', 'we will go with', 'we chose', 'confirmed that', 'agreed that']):
            decision_candidates.append(line)

    # 3. Sentiment detection (highly sensitive mapping)
    positive_words = ['great', 'excellent', 'happy', 'solved', 'success', 'good job', 'perfect', 'agree', 'thanks', 'awesome', 'excited', 'smoothly', 'resolved', 'fantastic', 'glad', 'appreciate', 'delighted', 'good']
    negative_words = ['problem', 'issue', 'fail', 'bad', 'delay', 'block', 'worry', 'error', 'disagree', 'mistake', 'vulnerability', 'risk', 'blocker', 'bug', 'critical issue', 'roadblock', 'concern']
    
    pos_count = sum(transcript_text.lower().count(w) for w in positive_words)
    neg_count = sum(transcript_text.lower().count(w) for w in negative_words)
    
    if pos_count > neg_count:
        sentiment_score = "Positive"
        sentiment_explanation = f"The meeting discussion had a positive and constructive tone, with {pos_count} positive signals indicating alignment and collaboration."
    elif neg_count > pos_count:
        sentiment_score = "Negative"
        sentiment_explanation = f"The meeting highlighted concerns, risks, or blockers, with {neg_count} negative signals indicating active challenges."
    else:
        sentiment_score = "Neutral"
        sentiment_explanation = "The meeting was informational and collaborative, maintaining a balanced and neutral professional tone."

    # 4. Priority detection (scan explicit cues first)
    priority = detect_explicit_priority(transcript_text)
    
    if not priority:
        # Heuristic inference if not explicitly specified
        if any(kw in transcript_text.lower() for kw in ['urgent', 'asap', 'critical', 'blocker', 'immediately', 'emergency', 'security risk', 'vulnerability', 'fatal']):
            priority = "High"
        elif any(kw in transcript_text.lower() for kw in ['low priority', 'backlog', 'future phase', 'non-critical', 'nice to have']):
            priority = "Low"
        else:
            priority = "Medium"

    # 5. Extract action items as short bullet tasks
    action_items = []
    for item in action_item_candidates[:4]:
        task_text = extract_clean_action(item)
        
        # Try to find a common name
        assignee = "Unassigned"
        match_name = re.search(r'\b(John|Sarah|David|Emily|Alex|Michael|Jessica|Tom|Kate|Anna|Bob|Alice|Ryan)\b', item, re.IGNORECASE)
        if match_name:
            assignee = match_name.group(1).capitalize()
            
        due_date = "Unassigned"
        if "by tomorrow" in item.lower():
            due_date = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
        elif "by friday" in item.lower():
            due_date = "Friday"
        elif "next week" in item.lower():
            due_date = "Next Week"
            
        action_items.append({
            "item_text": task_text,
            "assignee": assignee,
            "due_date": due_date
        })
        
    if not action_items:
        action_items = [{
            "item_text": "Follow up on key discussion topics and organize next review call",
            "assignee": "All Participants",
            "due_date": "Unassigned"
        }]

    # 6. Extract decisions as clean bullet points
    decisions = []
    for dec in decision_candidates[:3]:
        decisions.append(extract_clean_decision(dec))
        
    if not decisions:
        decisions = [
            "Agreed to move forward with the proposed project timelines",
            "Confirmed review meeting schedule for next milestones"
        ]

    # 7. Build non-truncated executive summary (180-250 words)
    summary = build_mock_summary(transcript_text, title, priority, sentiment_score, decisions, action_items)

    # 8. Calculate new metrics
    confidence_score = calculate_mock_confidence(transcript_text, action_items, decisions)
    health_score = calculate_mock_health(transcript_text, action_items, decisions, sentiment_score)
    health_reasoning = f"The meeting achieved strong alignment with a health rating of {health_score}/100. The discussion was structured around {len(decisions)} finalized decisions and {len(action_items)} action items."
    
    # 9. Extract risks
    risks = detect_risks_mock(transcript_text, sentiment_score)
    risks_json = json.dumps(risks)

    # 10. Extract executive insights
    blockers = [r["type"] for r in risks if r["severity"] == "High"]
    if not blockers and sentiment_score == "Negative":
         blockers = ["Team alignment issues"]
    takeaways = [f"Aligned on deliverables related to the {title} roadmap."]
    for d in decisions[:2]:
         takeaways.append(f"Decided: {d}")
    
    executive_insights_json = json.dumps({
        "takeaways": takeaways,
        "blockers": blockers,
        "effectiveness_score": health_score
    })

    # 11. Generate follow-up email
    follow_up_email = generate_mock_follow_up_email(title, summary, decisions, action_items)

    return {
        "title": title,
        "meeting_date": datetime.date.today().isoformat(),
        "summary": summary,
        "sentiment_score": sentiment_score,
        "sentiment_explanation": sentiment_explanation,
        "priority": priority,
        "confidence_score": confidence_score,
        "health_score": health_score,
        "health_reasoning": health_reasoning,
        "risks_json": risks_json,
        "executive_insights_json": executive_insights_json,
        "follow_up_email": follow_up_email,
        "action_items": action_items,
        "decisions": decisions
    }

def answer_chat_question(transcript_text, question, chat_history):
    """
    Answers a question about a meeting transcript using Gemini, with a context-restricted mock fallback.
    """
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    
    if not HAS_GEMINI or not api_key:
        # Rules-based Mock Conversational Bot
        print("Using Mock Conversational Chat Assistant fallback.")
        return answer_chat_question_mock(transcript_text, question)
        
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        chat_history_str = ""
        for turn in chat_history:
            chat_history_str += f"{turn['role'].capitalize()}: {turn['message']}\n"
            
        prompt = f"""
You are the Meeting Intelligence Assistant. Your objective is to answer the user's question about the following meeting transcript.

Meeting Transcript:
\"\"\"
{transcript_text}
\"\"\"

Chat History Context:
{chat_history_str}

User's Question:
{question}

Instructions:
1. Provide a professional, concise answer (under 120 words) based strictly on the transcript text.
2. If the user's question asks about something not mentioned in the transcript, politely reply: "I'm sorry, but that details was not discussed in this meeting."
3. Do not make up facts, assumptions, or include external knowledge.
"""
        response = model.generate_content(prompt)
        return response.text.strip()
        
    except Exception as e:
        print(f"Gemini Chat Assistant error: {e}. Falling back to mock chat.")
        return answer_chat_question_mock(transcript_text, question)

def answer_chat_question_mock(transcript_text, question):
    """Heuristic offline chatbot matching keywords in transcript lines."""
    question_lower = question.lower()
    lines = [l.strip() for l in transcript_text.split('\n') if l.strip()]
    
    # Check for speaker name keyword searches
    speakers = ['john', 'sarah', 'alex', 'emily', 'david', 'bob', 'alice']
    matched_speaker = None
    for s in speakers:
        if s in question_lower:
            matched_speaker = s.capitalize()
            break
            
    if matched_speaker:
        speaker_lines = []
        for line in lines:
            if line.lower().startswith(matched_speaker.lower() + ":") or (matched_speaker.lower() in line.lower() and ":" in line):
                speaker_lines.append(line)
        if speaker_lines:
            snippet = "\n".join(speaker_lines[:3])
            return f"According to the transcript details, {matched_speaker} stated:\n\n{snippet}"
            
    # Check for specific topic keywords
    topics = {
        "action": ["action items", "todo", "tasks", "task"],
        "decision": ["decision", "decisions", "decided", "agreed"],
        "priority": ["priority", "urgency", "urgent"],
        "sentiment": ["sentiment", "tone", "vibe"],
        "database": ["database", "sqlite", "schemas", "connection"],
        "design": ["design", "wireframes", "ui", "mocks", "colors"],
        "security": ["security", "ssl", "api keys", "keys", "vulnerability"]
    }
    
    matched_topic = None
    for topic, keywords in topics.items():
        if any(kw in question_lower for kw in keywords):
            matched_topic = topic
            break
            
    if matched_topic:
        relevant_lines = []
        for line in lines:
            if any(kw in line.lower() for kw in topics[matched_topic]):
                relevant_lines.append(line)
        if relevant_lines:
            snippet = "\n".join(relevant_lines[:3])
            return f"I found the following discussion regarding '{matched_topic}' in the transcript:\n\n{snippet}"
            
    # Fallback response
    return "I scanned the transcript and could not find a direct reference to that topic. Please ask a question about specific speakers (e.g. John, Sarah) or key meeting agenda topics (e.g. actions, decisions, database, design)."
