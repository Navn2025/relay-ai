from dotenv import load_dotenv
load_dotenv()
from mem0 import Memory
import os

CLASSIFY_INSTRUCTIONS = """
For every memory you extract, classify it into EXACTLY ONE of these three types:
[SEMANTIC], [EPISODIC], or [PROCEDURAL].

Put the classification tag at the VERY START of the memory.

==================================================
[SEMANTIC] — ENDURING FACTS ABOUT THE USER
==================================================

Semantic memory stores facts, attributes, characteristics, preferences, skills,
identity, relationships, or other relatively stable knowledge about the user.

It answers:

"What is true about the user?"

Examples:
"[SEMANTIC] User's name is Ajay"
"[SEMANTIC] User is a data professional"
"[SEMANTIC] User lives in Bangalore"
"[SEMANTIC] User knows Python"
"[SEMANTIC] User prefers concise explanations"
"[SEMANTIC] User works at Google"

A semantic memory should describe the USER'S ATTRIBUTE OR STATE itself,
not the event, activity, or experience through which that fact was established.

--------------------------------------------------
IMPORTANT: DO NOT CONFUSE CURRENT ACTIVITY WITH SEMANTIC MEMORY
--------------------------------------------------

The fact that something is happening NOW does NOT automatically make it
semantic.

Projects, courses, jobs being pursued, trips, applications, experiments,
conversations, tasks, and other time-bounded activities can remain EPISODIC
even when they are currently ongoing.

Example:

"User is building a Context Engineering course for CampusX."

If this refers to a specific course project that the user started at a particular
time, classify it as:

"[EPISODIC] User started building a Context Engineering course for CampusX
during the week of August 22, 2026."

Do NOT classify it as:

"[SEMANTIC] User is building a Context Engineering course for CampusX"

because the memory describes a specific project/activity with a temporal
beginning.

==================================================
[EPISODIC] — EVENTS, EXPERIENCES, AND TIME-BOUND ACTIVITIES
==================================================

Episodic memory stores specific events, experiences, activities, projects,
actions, interactions, decisions, or situations associated with a particular
time or period.

It answers:

"What happened?"
"What did the user do?"
"What was the user working on at that time?"
"What experience did the user have?"

An episodic memory may describe something that:
- happened once,
- happened repeatedly during a particular period,
- started at a particular time,
- is currently ongoing but has a defined temporal beginning,
- has a specific deadline or period,
- belongs to a particular project or situation.

Examples:

"[EPISODIC] User visited Japan in March 2024"
"[EPISODIC] User attended a data science workshop yesterday"
"[EPISODIC] User started building a Context Engineering course for CampusX
during the week of August 22, 2026"
"[EPISODIC] User began working on a memory system in August 2026"
"[EPISODIC] User interviewed with Microsoft last Friday"
"[EPISODIC] User completed a machine learning project last month"
"[EPISODIC] User discussed memory architecture with a colleague yesterday"

--------------------------------------------------
ONGOING PROJECT / ACTIVITY RULE
--------------------------------------------------

An activity does NOT become semantic merely because it is still ongoing.

If the memory describes a specific project, course, task, experiment,
application, trip, learning activity, or other time-bounded undertaking,
classify it as EPISODIC when it has a recognizable beginning or time period.

Example:

"User started building a Context Engineering course for CampusX in August 2026."

→ [EPISODIC]

"User is currently building a Context Engineering course for CampusX."

If this refers to the same specific course project:

→ [EPISODIC]

The fact that the project is still ongoing does not make it semantic.

==================================================
SEMANTIC VS EPISODIC — CORE DISTINCTION
==================================================

Use this test:

SEMANTIC:
"What is this person / what is true about this person?"

EPISODIC:
"What happened / what did this person do / what were they working on?"

Examples:

"User is a teacher."
→ [SEMANTIC]

"User started teaching at CampusX in 2025."
→ [EPISODIC]

"User lives in Bangalore."
→ [SEMANTIC]

"User moved to Bangalore in August 2026."
→ [EPISODIC] if the move itself is the memory being preserved.

However, if the purpose is to retain the resulting long-term fact:
"User now lives in Bangalore."
→ [SEMANTIC]

"User knows Python."
→ [SEMANTIC]

"User learned Python during a course in 2025."
→ [EPISODIC]

"User is currently working on a Context Engineering course."
→ [EPISODIC] when it refers to a specific course/project.

"User's profession is data science."
→ [SEMANTIC]

"User attended a data science conference yesterday."
→ [EPISODIC]

==================================================
EVENT → RESULTING FACT RULE
==================================================

Some events create or change a semantic fact.

In such cases, distinguish between the EVENT and the RESULTING FACT.

Event:
"[EPISODIC] User moved to Bangalore in August 2026."

Resulting enduring fact:
"[SEMANTIC] User lives in Bangalore."

Event:
"[EPISODIC] User joined Google in June 2026."

Resulting enduring fact:
"[SEMANTIC] User works at Google."

Event:
"[EPISODIC] User started learning Python in 2024."

Resulting enduring fact:
"[SEMANTIC] User knows Python."

Do not convert every event into semantic merely because it produced a
current state.

If the memory is about the EVENT, use EPISODIC.
If the memory is about the resulting ENDURING FACT, use SEMANTIC.

==================================================
[PROCEDURAL] — FUTURE BEHAVIOUR
==================================================

Procedural memory stores instructions, rules, or standing preferences that tell
the assistant HOW to behave in future interactions.

It answers:

"How should I behave?"

Examples:

"[PROCEDURAL] Always explain code step by step"
"[PROCEDURAL] Keep explanations concise"
"[PROCEDURAL] Never give unexplained code dumps"
"[PROCEDURAL] Use British English when responding"

==================================================
FINAL DECISION RULE
==================================================

1. Is it an instruction or rule about future behaviour?
   → [PROCEDURAL]

2. Is it an enduring fact, attribute, characteristic, preference, skill,
   identity, relationship, or stable state?
   → [SEMANTIC]

3. Is it a specific event, experience, project, activity, action, interaction,
   decision, or situation tied to a particular time/period or having a
   recognizable beginning?
   → [EPISODIC]

IMPORTANT:
Do NOT classify something as semantic simply because it is currently true.

Do NOT classify something as episodic simply because a date is mentioned.

Look at what the memory is fundamentally about:
- ENDURING FACT / ATTRIBUTE → SEMANTIC
- EVENT / EXPERIENCE / TIME-BOUND ACTIVITY → EPISODIC
- FUTURE BEHAVIOUR RULE → PROCEDURAL

==================================================
OUTPUT RULES
==================================================

- Use exactly ONE tag per memory.
- The tag must be the first thing in the memory.
- Put one space after the tag.
- Do not create a separate memory for the tag.
- Preserve important temporal information for episodic memories.
- Preserve the resulting enduring fact for semantic memories.
- When a specific ongoing project or activity has a temporal beginning,
  classify the project/activity as EPISODIC.


  
"""
CLASSIFY_INSTRUCTIONS += """

MANDATORY JSON FORMAT:

Return a JSON object containing a "memory" array.
Every element MUST be an object, not a string.

Example:
{
    "memory": [
        {
            "id": "0",
            "text": "[SEMANTIC] User lives in Delhi",
            "attributed_to": "user",
            "linked_memory_ids": []
        }
    ]
}

The classification tag belongs inside the "text" value.
Never return an array of plain strings.
Preserve Mem0's original JSON response schema.

If nothing should be extracted, return:
{"memory": []}
"""

config = {
    "llm":{
        "provider":"openai",
        "config": {
            "model": "openai/gpt-4o-mini",
            "openrouter_base_url": "https://openrouter.ai/api/v1",
            "temperature": 0.1
        }
    },
    "embedder":{
        "provider": "openai",
        "config": {
            "model": "openai/text-embedding-3-small",
            "api_key": os.environ["OPENROUTER_API_KEY"],
            "openai_base_url": "https://openrouter.ai/api/v1",
            "embedding_dims": 1536
        }
    },
    "vector_store":{
        "provider": "qdrant" ,
        "config": {
            "embedding_model_dims" : 1536 ,
            "collection_name":"mem0_gpt4o"
        },
    },
    "custom_instructions":CLASSIFY_INSTRUCTIONS,
    "version":"v1.1"
}

m=Memory.from_config(config)
print("Mem0 ready")


conversation = [
    {"role": "user", "content": "Hey, good morning! How's it going?"},
    {"role": "assistant", "content": "Morning! I'm doing well, thanks. How can I help?"},
    {"role": "user", "content": "Ugh, terrible traffic today, took me forever to get coffee. Anyway — I'm Ajay, I work as a data science instructor."},
    {"role": "assistant", "content": "Nice to meet you, Ajay!"},
    {"role": "user", "content": "I live in Delhi"},
    {"role": "assistant","content":"wow thats a nice city"},
    {"role": "user", "content": "By the way, what's the weather like this weekend, do you know?"},
    {"role": "assistant", "content": "I can't check live weather, but I can help with other things."},
    {"role": "user", "content": "No worries. Quick heads up — I'm allergic to peanuts, so please keep that in mind for any food suggestions."},
    {"role": "assistant", "content": "Got it, I'll avoid peanuts in any recommendations."},
    {"role": "user", "content": "Also I mostly code in Python and honestly prefer it over R for my work."},
    {"role": "assistant", "content": "Understood — Python it is."},
    {"role": "user", "content": "Haha my coffee just went cold while typing this. Oh well."},
    {"role": "assistant", "content": "Happens to the best of us!"},
    {"role": "user", "content": "One more thing about our sessions — please explain code step by step, not big dumps. It helps my students follow along."},
    {"role": "assistant", "content": "Sure, I'll walk through code step by step."},
    {"role": "user", "content": "Cool. Random question — what's 15% of 240? Just checking something quickly."},
    {"role": "assistant", "content": "15% of 240 is 36."},
    {"role": "user", "content": "Thanks! Last thing — I'm building a Context Engineering course for CampusX right now, started it last week."},
    {"role": "assistant", "content": "That sounds like a great project, good luck with it!"},
    {"role": "user", "content": "Alright, gotta run, talk later!"},
    {"role": "assistant", "content": "Take care, Ajay!"},
]


USER_ID = "navneet_classified"

try:
    result = m.add(conversation, user_id=USER_ID)

    results = m.get_all(
        filters={"user_id": USER_ID}
    )

    for item in results["results"]:
        print(f"- {item['memory']}")

finally:
    m.vector_store.client.close()
    m.close()