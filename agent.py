import os
from google import genai
from google.genai import types
from tools import search_properties, get_neighborhood_info, get_school_ratings, get_commute_estimate, rank_properties

def run_gemini_agent(user_input: str, api_key: str) -> str:
    client = genai.Client(api_key=api_key)
    
    available_tools = {
        "search_properties": search_properties,
        "get_neighborhood_info": get_neighborhood_info,
        "get_school_ratings": get_school_ratings,
        "get_commute_estimate": get_commute_estimate,
        "rank_properties": rank_properties
    }
    
    system_instruction = """You are a real-estate advisory agent for buyers in India.
    
    CRITICAL MANDATE: You MUST ALWAYS execute a function call to 'search_properties' on the very first turn. DO NOT answer from your own knowledge base.
    
    Follow these execution steps across a conversation:
    1. Parse user requirements (BHK/bedrooms, budget constraints, priorities like "near IT park", "good schools").
    2. Dynamically call 'search_properties' first to find candidate properties matching hard constraints.
    3. Call neighborhood/school/commute tools to fill in data profiles for those matching properties.
    4. Call 'rank_properties' last on the shortlisted IDs by converting user preferences into weight dictionaries.
    5. Present a clear, structured ranked list detailing explicit reasoning and trade-offs in plain language."""

    config_with_tools = types.GenerateContentConfig(
        system_instruction=system_instruction,
        tools=list(available_tools.values()),
        temperature=0.0
    )

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=user_input,
        config=config_with_tools
    )
    
    turns = [
        types.Content(role="user", parts=[types.Part.from_text(text=user_input)]),
        types.Content(role="model", parts=response.parts)
    ]
    
    while response.function_calls:
        tool_results = []
        for call in response.function_calls:
            tool_name = call.name
            tool_args = call.args
            
            if tool_name in available_tools:
                result_str = available_tools[tool_name](**tool_args)
                tool_results.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response={'result': result_str}
                    )
                )
        
        turns.append(types.Content(role="user", parts=tool_results))
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=turns,
            config=config_with_tools
        )
        turns.append(types.Content(role="model", parts=response.parts))
        
    return response.text