import os
import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from config import Config
import database
from services.parser_service import extract_text_from_bytes
from services.ai_service import analyze_transcript

app = Flask(__name__)
app.config.from_object(Config)

# Set database path in environment so database.py picks it up
os.environ['DATABASE_PATH'] = app.config['DATABASE_PATH']

# Ensure database is initialized before starting
db_file = app.config['DATABASE_PATH']
if not os.path.exists(db_file):
    print("Database file not found. Initializing schema...")
    try:
        database.init_db()
        print("Database initialized successfully.")
    except Exception as e:
        print(f"Error initializing database: {e}")

@app.route('/')
def index():
    """Dashboard homepage showcasing meeting lists and high-level charts."""
    try:
        stats = database.get_dashboard_statistics()
        meetings = database.get_all_meetings()
        return render_template('dashboard.html', stats=stats, meetings=meetings)
    except Exception as e:
        return f"An error occurred loading the dashboard: {e}", 500

@app.route('/upload', methods=['GET'])
def upload_page():
    """Upload page for uploading a text/PDF file or pasting a transcript."""
    return render_template('upload.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Endpoint that processes transcript submission (file upload or manual paste).
    Extracts text, sends it to the AI Service, saves it to the database, and redirects.
    """
    title = request.form.get('title', '').strip()
    meeting_date = request.form.get('meeting_date', '').strip()
    raw_text = request.form.get('transcript_paste', '').strip()
    
    # Check if a file was uploaded instead
    uploaded_file = request.files.get('transcript_file')
    
    # Validate date
    if not meeting_date:
        meeting_date = datetime.date.today().isoformat()
        
    extracted_text = ""
    
    if uploaded_file and uploaded_file.filename != '':
        filename = uploaded_file.filename
        try:
            file_bytes = uploaded_file.read()
            extracted_text = extract_text_from_bytes(file_bytes, filename)
        except Exception as e:
            flash(f"Error parsing file: {str(e)}", "danger")
            return redirect(url_for('upload_page'))
    elif raw_text:
        extracted_text = raw_text
    else:
        flash("Please upload a file or paste a meeting transcript to analyze.", "warning")
        return redirect(url_for('upload_page'))
        
    if not extracted_text.strip():
        flash("The transcript content is empty. Please provide valid meeting text.", "warning")
        return redirect(url_for('upload_page'))
        
    try:
        # Perform AI analysis (or mock fallback if API is not setup)
        insights = analyze_transcript(extracted_text)
        
        # Override title/date if specified by the user manually, otherwise use AI-detected ones
        final_title = title if title else insights.get('title', 'Untitled Meeting')
        final_date = meeting_date if meeting_date else insights.get('meeting_date', datetime.date.today().isoformat())
        
        # Save meeting data
        meeting_id = database.save_meeting(
            title=final_title,
            meeting_date=final_date,
            raw_transcript=extracted_text,
            summary=insights.get('summary', ''),
            sentiment_score=insights.get('sentiment_score', 'Neutral'),
            sentiment_explanation=insights.get('sentiment_explanation', ''),
            priority=insights.get('priority', 'Medium'),
            action_items=insights.get('action_items', []),
            decisions=insights.get('decisions', []),
            confidence_score=insights.get('confidence_score', 80),
            health_score=insights.get('health_score', 75),
            health_reasoning=insights.get('health_reasoning', ''),
            risks_json=insights.get('risks_json', '[]'),
            executive_insights_json=insights.get('executive_insights_json', '{}'),
            follow_up_email=insights.get('follow_up_email', '')
        )
        
        flash("Meeting analyzed and saved successfully!", "success")
        return redirect(url_for('meeting_detail', meeting_id=meeting_id))
        
    except Exception as e:
        flash(f"Error running analysis: {str(e)}", "danger")
        return redirect(url_for('upload_page'))

@app.route('/meeting/<int:meeting_id>')
def meeting_detail(meeting_id):
    """Details view page for a specific meeting, showing its insights."""
    meeting = database.get_meeting_by_id(meeting_id)
    if not meeting:
        flash("Meeting not found.", "danger")
        return redirect(url_for('index'))
        
    action_items = database.get_action_items_for_meeting(meeting_id)
    decisions = database.get_decisions_for_meeting(meeting_id)
    
    return render_template(
        'meeting_detail.html',
        meeting=meeting,
        action_items=action_items,
        decisions=decisions
    )

@app.route('/decisions')
def decision_log():
    """Render consolidated log of decisions across all meetings."""
    try:
        decisions = database.get_all_decisions()
        return render_template('decisions.html', decisions=decisions)
    except Exception as e:
        return f"An error occurred loading the decisions log: {e}", 500

@app.route('/meeting/<int:meeting_id>/chat', methods=['POST'])
def meeting_chat(meeting_id):
    """Conversational assistant query for a specific meeting transcript."""
    meeting = database.get_meeting_by_id(meeting_id)
    if not meeting:
        return jsonify({'error': 'Meeting not found'}), 404
        
    data = request.get_json() or {}
    question = data.get('question', '').strip()
    if not question:
        return jsonify({'error': 'Question is required'}), 400
        
    try:
        # Get chat history
        raw_history = database.get_chat_history(meeting_id)
        chat_history = [{'role': h['role'], 'message': h['message']} for h in raw_history]
        
        # Answer question using services/ai_service.py
        from services.ai_service import answer_chat_question
        answer = answer_chat_question(meeting['raw_transcript'], question, chat_history)
        
        # Save turn to database
        database.save_chat_message(meeting_id, 'user', question)
        database.save_chat_message(meeting_id, 'assistant', answer)
        
        return jsonify({
            'success': True,
            'question': question,
            'answer': answer
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/meeting/<int:meeting_id>/chat/history')
def chat_history(meeting_id):
    """Retrieves chat logs for a given meeting ID."""
    try:
        raw_history = database.get_chat_history(meeting_id)
        history = [{'role': h['role'], 'message': h['message']} for h in raw_history]
        return jsonify({'success': True, 'history': history})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/meeting/delete/<int:meeting_id>', methods=['POST'])
def delete_meeting(meeting_id):
    """Deletes a meeting from the database."""
    conn = database.get_db_connection()
    try:
        conn.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))
        conn.commit()
        flash("Meeting deleted successfully.", "success")
    except Exception as e:
        flash(f"Failed to delete meeting: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for('index'))

@app.route('/action-item/toggle/<int:item_id>', methods=['POST'])
def toggle_action_item(item_id):
    """API endpoint to toggle action item status between Pending and Completed."""
    data = request.get_json() or {}
    new_status = data.get('status')
    
    if new_status not in ['Pending', 'Completed']:
        return jsonify({'error': 'Invalid status'}), 400
        
    try:
        database.update_action_item_status(item_id, new_status)
        return jsonify({'success': True, 'new_status': new_status})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard-stats')
def api_dashboard_stats():
    """JSON API endpoint serving meeting aggregates for dashboard visual analytics."""
    try:
        stats = database.get_dashboard_statistics()
        # Convert sqlite Row objects to list of dicts for JSON serialization
        recent_meetings = []
        for m in stats['recent_meetings']:
            recent_meetings.append({
                'id': m['id'],
                'title': m['title'],
                'meeting_date': m['meeting_date'],
                'sentiment_score': m['sentiment_score'],
                'priority': m['priority']
            })
        
        return jsonify({
            'total_meetings': stats['total_meetings'],
            'total_action_items': stats['total_action_items'],
            'pending_action_items': stats['pending_action_items'],
            'completed_action_items': stats['completed_action_items'],
            'sentiment_counts': stats['sentiment_counts'],
            'priority_counts': stats['priority_counts'],
            'recent_meetings': recent_meetings
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)