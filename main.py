import os
import time
import requests
from datetime import datetime
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from crewai_tools import SerperDevTool

load_dotenv()

llm = LLM(
    model="groq/llama-3.3-70b-versatile",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.1,
    max_tokens=800
)

search_tool = SerperDevTool()

# ── AIRTABLE ──
def save_to_airtable(run_data):
    url = f"https://api.airtable.com/v0/{os.getenv('AIRTABLE_BASE_ID')}/Runs"
    headers = {
        "Authorization": f"Bearer {os.getenv('AIRTABLE_API_KEY')}",
        "Content-Type": "application/json"
    }
    payload = {"fields": {
        "Run ID": run_data.get("run_id", ""),
        "Timestamp": datetime.utcnow().isoformat(),
        "Business Problem": run_data.get("business_problem", "")[:500],
        "Risk If Ignored": run_data.get("output", "")[:500]
    }}
    try:
        r = requests.post(url, headers=headers, json=payload)
        print("✅ Saved to Airtable" if r.status_code == 200 else f"⚠️ Airtable: {r.text}")
    except Exception as e:
        print(f"⚠️ Airtable failed: {e}")

def send_to_slack(message):
    url = os.getenv("SLACK_WEBHOOK_URL")
    try:
        r = requests.post(url, json={"text": message})
        print("✅ Sent to Slack" if r.status_code == 200 else f"⚠️ Slack: {r.text}")
    except Exception as e:
        print(f"⚠️ Slack failed: {e}")

# ── AGENTS ──
data_interpreter = Agent(
    role="Data Interpreter",
    goal="Extract structured signals from a business problem",
    backstory="Senior business analyst who decodes messy situations into clean intelligence.",
    llm=llm, verbose=True
)

market_intelligence = Agent(
    role="Market Intelligence Analyst",
    goal="Find live market trends using web search",
    backstory="Market research specialist. Always searches before concluding.",
    tools=[search_tool], llm=llm, verbose=True, max_iter=2
)

competitive_signal = Agent(
    role="Competitive Signal Tracker",
    goal="Find what named competitors did recently",
    backstory="Competitive intelligence analyst focused on real recent moves.",
    tools=[search_tool], llm=llm, verbose=True, max_iter=2
)

pattern_recognition = Agent(
    role="Pattern Recognition Specialist",
    goal="Match business situation to known failure patterns and playbooks",
    backstory="Strategy expert who has studied hundreds of business failures and turnarounds.",
    llm=llm, verbose=True
)

decision_synthesis = Agent(
    role="Decision Synthesis Agent",
    goal="Synthesise all intelligence into a structured Decision Brief",
    backstory="Chief strategy officer. Gives clear recommendations, never hedges.",
    llm=llm, verbose=True
)

def run_signal(business_input):
    print("\n⏳ Running Agent 1: Data Interpreter...")
    t1 = Task(
        description=f"Analyse this and return: Core Problem, Key Metrics, Stakeholders, Success Definition, Top 3 Questions.\n\n{business_input}",
        expected_output="Structured business intelligence brief.",
        agent=data_interpreter
    )
    r1 = Crew(agents=[data_interpreter], tasks=[t1], process=Process.sequential, verbose=True).kickoff()
    print("\n✅ Agent 1 done. Waiting 15s...\n")
    time.sleep(15)

    print("\n⏳ Running Agent 2: Market Intelligence...")
    t2 = Task(
        description=f"Search for 1 current trend in D2C chai India 2025. Return 3 bullet points max.\n\nContext: {business_input[:200]}",
        expected_output="3 bullet points on current market trends.",
        agent=market_intelligence
    )
    r2 = Crew(agents=[market_intelligence], tasks=[t2], process=Process.sequential, verbose=True).kickoff()
    print("\n✅ Agent 2 done. Waiting 15s...\n")
    time.sleep(15)

    print("\n⏳ Running Agent 3: Competitive Signal...")
    t3 = Task(
        description=f"Search for recent news on Chaayos OR Third Wave Coffee. Return 2-3 specific moves.\n\nContext: {business_input[:200]}",
        expected_output="2-3 specific recent competitor moves.",
        agent=competitive_signal
    )
    r3 = Crew(agents=[competitive_signal], tasks=[t3], process=Process.sequential, verbose=True).kickoff()
    print("\n✅ Agent 3 done. Waiting 15s...\n")
    time.sleep(15)

    print("\n⏳ Running Agent 4: Pattern Recognition...")
    t4 = Task(
        description=f"Identify which failure pattern this matches (Death by CAC / Channel dependency / PMF erosion / Competitive displacement). Give pattern name, why it matches, and the playbook.\n\n{business_input}",
        expected_output="Pattern name, diagnosis, and playbook.",
        agent=pattern_recognition
    )
    r4 = Crew(agents=[pattern_recognition], tasks=[t4], process=Process.sequential, verbose=True).kickoff()
    print("\n✅ Agent 4 done. Waiting 15s...\n")
    time.sleep(15)

    print("\n⏳ Running Agent 5: Decision Synthesis...")
    t5 = Task(
        description=f"""Synthesise these findings into a Decision Brief:

AGENT 1 - SITUATION: {str(r1)[:400]}
AGENT 2 - MARKET: {str(r2)[:400]}
AGENT 3 - COMPETITORS: {str(r3)[:400]}
AGENT 4 - PATTERN: {str(r4)[:400]}

Original problem: {business_input}

Return exactly:
SITUATION DECODED
WHAT THE MARKET IS DOING
WHAT COMPETITORS DID
ROOT CAUSE
3 IMMEDIATE ACTIONS
RISK IF YOU DO NOTHING
ONE METRIC TO WATCH
30-DAY FORECAST
CONFIDENCE SCORE (%)""",
        expected_output="Complete Decision Brief.",
        agent=decision_synthesis
    )
    r5 = Crew(agents=[decision_synthesis], tasks=[t5], process=Process.sequential, verbose=True).kickoff()

    final = str(r5)
    print("\n" + "="*60)
    print("SIGNAL DECISION BRIEF")
    print("="*60)
    print(final)

    run_id = f"RUN-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
    save_to_airtable({"run_id": run_id, "business_problem": business_input, "output": final})
    send_to_slack(f"*SIGNAL Decision Brief*\n\n{final[:2900]}\n\n_Run ID: {run_id}_")
    return final

if __name__ == "__main__":
    test_input = """
    UrbanSip is a D2C chai brand based in Hyderabad. 
    Monthly revenue has dropped 23% over the last 2 months. 
    Customer acquisition cost has gone up from ₹180 to ₹310. 
    Their main competitors are Chaayos and Third Wave Coffee. 
    They tried running Instagram ads last month but saw no improvement. 
    They need to decide whether to cut ad spend or double down.
    """
    run_signal(test_input)