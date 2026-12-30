from langchain_core.tools import tool

@tool
def search_emails(query: str) -> str:
    """Search emails using a subject, sender or content."""
    return f"Emails matching {query}"

@tool
def create_event(title: str) -> str:
    """Schedule a new calendar event or meeting."""
    return f"Created event: {title}"

@tool
def search_documents(query: str) -> str:
    """Find relevant documents and files."""
    return f"Documents matching {query}"

@tool
def get_weather(city: str) -> dict:
    """Get the temperature of a city in Celsius."""

    temperatures = {
        "indore": 23,
        "delhi": 19,
        "mumbai": 30
    }

    return {
        "city": city,
        "temperature": temperatures[city.lower()]
    }
@tool
def convert_temperature(celsius: float) -> dict:
    """Convert Celsius temperature to Fahrenheit."""

    return {
        "fahrenheit": round(celsius * 9 / 5 + 32, 2)
    }
TOOL_REGISTRY = {
    t.name: t
    for t in [
        search_emails,
        create_event,
        search_documents,
        get_weather,
        convert_temperature
    ]
}