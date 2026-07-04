# AI Property Advisor Agent

A conversational agent that takes natural-language housing requirements (e.g. *"I need a 2BHK under ₹80 lakh near an IT park with good schools"*), autonomously decides which tools to call, gathers property + neighbourhood data, ranks candidates against the user's stated priorities, and explains each ranking in plain language.

## Architecture

```
User (chat)
    |
    v
Agent (Gemini, tool-use loop)  <-- decides which tools to call, in what order
    |
    v
Tools  (search_properties | get_neighborhood_info | get_school_ratings
         | get_commute_estimate | rank_properties)
    |
    v
Data sources (data/properties.json, data/neighborhoods.json  -- MOCKED)
    |
    v
Reasoning (Gemini combines tool results, weighs trade-offs)
    |
    v
Ranked property list + per-property explanation, returned to chat

```

Nothing in `agent.py` hardcodes "if user mentions schools, call get_school_ratings." Gemini receives all five tool schemas dynamically on every turn via the modern `google-genai` SDK and picks which ones to invoke, with what arguments, and in what sequence, based on its own reasoning of the conversation context. `agent.py` executes the tool calls sequentially and feeds the context back to the model until it generates its final structural text response.

## What's real vs. mocked

* **Real**: The agent reasoning/tool-selection loop (Gemini's native tool-calling architecture), the multi-signal ranking matrix math, the reactive Streamlit chat interface, and multi-turn follow-ups.


* **Mocked**: `data/properties.json` (8 sample Bangalore listings mapped with exact numerical keys like `price_lakh` and `bhk`) and `data/neighborhoods.json` (schools, IT parks, safety indices, and traffic metrics for 5 localities).



### Why Mocked Data is Used

Mocked data is used to provide a predictable sandboxed database for the evaluation. This ensures that testing the core AI agent logic remains fast, reliable, and completely unaffected by third-party API rate limits, pricing blocks, or unexpected network dropouts.

## Setup

This project requires a modern runtime setup environment (**Python 3.10 or higher**). Follow these exact steps to initialize your isolated virtual environment:

```cmd
# Clone your repository
git clone <your-repo-url>

# Navigate to the project directory
cd realty-agent

# Create an isolated virtual environment using Python 3.11
py -3.11 -m venv venv

# Activate the virtual environment (Windows)
call venv\Scripts\activate

# Install the updated project dependencies inside the active environment
pip install -r requirements.txt

```

## Run

Launch the conversational dashboard:

```cmd
streamlit run app.py

```

1. Open the local URL Streamlit prints (usually `http://localhost:8501`).


2. Securely paste your live **Gemini API Key** into the text box located in the left sidebar menu to authenticate the system.

## Try it

* *"I need a 2BHK under ₹80 lakh near an IT park with good schools"*

* *"Something in Electronic City, budget is tighter, ₹60 lakh"*

* *"Actually schools matter more to me than price"*

* *"What about Hebbal instead?"*


Expand the tool status container under any response to see exactly which tools were called, with what arguments, and what they returned — useful for verifying the agent isn't hardcoded.

## Project structure

```
realty-agent/
├── app.py              # Streamlit conversational web dashboard
├── agent.py            # Gemini tool-use loop (the "brain")
├── tools.py            # Complete type-safe tool implementations + schema definitions
├── data/
│   ├── properties.json     # Mock database property listings
│   └── neighborhoods.json  # Mock database neighborhood/school/IT profile records
├── requirements.txt    # Project dependencies
├── README.md           # Core project introduction overview

```

## Running without Streamlit (plain CLI / script)

`agent.py` exposes `run_gemini_agent(user_input, api_key)`, which is entirely UI-agnostic. You can drive it from a plain Python script:

```python
import os
from agent import run_gemini_agent

api_key = "your-api-key-here"
user_input = "2BHK under 80 lakh near an IT park with good schools in Bangalore"

response_text = run_gemini_agent(user_input, api_key)
print(response_text)

```