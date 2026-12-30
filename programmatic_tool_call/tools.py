from langchain_core.tools import tool


@tool
def get_weather(city: str) -> dict:
    """Get the temperature of a city in Celsius."""

    data = {
        "indore": 23,
        "delhi": 19,
        "mumbai": 30,
        "pune": 25,
        "bangalore": 22
    }

    city = city.lower()

    if city not in data:
        raise ValueError("City not found")

    return {
        "city": city,
        "temperature": data[city]
    }


TOOL_REGISTRY = {
    get_weather.name: get_weather
}

TOOL_OUTPUT_SCHEMAS = {
    "get_weather": {
        "city": "string",
        "temperature": "number"
    }
}

if __name__ == "__main__":
    print(get_weather.invoke({"city": "Indore"}))