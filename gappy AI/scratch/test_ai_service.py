import sys
import os
import json

# Append current directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ai_service import analyze_transcript

def test_ai_analysis():
    print("Testing Mock AI Extraction logic...")
    
    # 1. Test transcript with explicit multiline priority and positive sentiment words
    sample_transcript = """
    Emily: We must resolve the login issues immediately.
    Priority:
    High
    John: Agreed. I will take care of the database connection leaks by tomorrow.
    Sarah: Excellent. I am happy to report the new UI layout is perfect. I will finalize the style templates today.
    Emily: That is great news, Sarah. Thanks for the update.
    John: We also decided to use HSL colors for our styling standard.
    Sarah: Yes, that is confirmed.
    """
    
    res = analyze_transcript(sample_transcript)
    
    print("\n--- TEST RESULTS ---")
    print(f"Title: {res['title']}")
    print(f"Date: {res['meeting_date']}")
    print(f"Sentiment: {res['sentiment_score']} ({res['sentiment_explanation']})")
    print(f"Priority: {res['priority']}")
    
    # Word count check
    word_cnt = len(res['summary'].split())
    print(f"Summary Word Count: {word_cnt}")
    print("Summary:")
    print(res['summary'])
    
    print("\nAction Items:")
    for item in res['action_items']:
        print(f" - {item['item_text']} (Assignee: {item['assignee']}, Due: {item['due_date']})")
        
    print("\nDecisions:")
    for dec in res['decisions']:
        print(f" - {dec}")

    # Assertions to verify requirements
    assert res['sentiment_score'] == 'Positive', f"Expected Positive, got {res['sentiment_score']}"
    assert res['priority'] == 'High', f"Expected High, got {res['priority']}"
    assert 180 <= word_cnt <= 250, f"Expected 180-250 words, got {word_cnt}"
    
    # Confidence & Health Score checks
    print(f"\nAI Confidence Score: {res['confidence_score']}%")
    print(f"Meeting Health Score: {res['health_score']}/100")
    print(f"Health Reasoning: {res['health_reasoning']}")
    
    assert 'confidence_score' in res, "Missing confidence_score"
    assert 70 <= res['confidence_score'] <= 98, f"Confidence score out of bounds: {res['confidence_score']}"
    assert 'health_score' in res, "Missing health_score"
    assert 0 <= res['health_score'] <= 100, f"Health score out of bounds: {res['health_score']}"
    assert 'health_reasoning' in res, "Missing health_reasoning"
    
    # Enterprise upgrades verification
    assert 'risks_json' in res, "Missing risks_json"
    risks = json.loads(res['risks_json'])
    assert len(risks) > 0, "No risks detected"
    print(f"Risks Detected: {risks}")
    
    assert 'executive_insights_json' in res, "Missing executive_insights_json"
    insights = json.loads(res['executive_insights_json'])
    assert 'takeaways' in insights, "Missing takeaways in insights"
    print(f"Executive Insights: {insights}")
    
    assert 'follow_up_email' in res, "Missing follow_up_email"
    print(f"Follow-up Email Template Length: {len(res['follow_up_email'])} chars")
    
    print("\nAll assertions passed successfully!")

if __name__ == '__main__':
    test_ai_analysis()
