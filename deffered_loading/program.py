from executor import execute_tool

cities = ["Indore", "Delhi", "Mumbai"]

temperatures = []

for city in cities:
    result = execute_tool(
        name="get_weather",
        arguments={"city": city}
    )

    temperatures.append(result["temperature"])

average = sum(temperatures) / len(temperatures)

print(f"Average temperature: {average}°C")