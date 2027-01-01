"""Live check that the LLM can tell which project a caller means."""
import asyncio

from memory.project_router import NEW, ProjectRouter

FOOD = '{"project":"Food Delivery App","objective":"Build a food delivery app","target_users":["College students"],"features":["Online payments","Order tracking"],"platforms":["Android"],"budget":"50000 rupees"}'
GYM = '{"objective":"Build a gym booking website","platforms":["Web"]}'
ONE = "Are we continuing the Food Delivery App, or is this something new?"
TWO = "Are we continuing the Food Delivery App, the gym booking website, or is this something new?"
ASK = "Got it. What's your rough budget for it?"

# (projects, current, Relay's last words, caller's words, expected)
CASES = [
    ([FOOD], None, ONE, "Yes, let's continue.", 0),
    ([FOOD], None, ONE, "haan wahi wala", 0),
    ([FOOD], None, ONE, "I want to add a rating feature to the food app", 0),
    ([FOOD], None, ONE, "No, a new app.", NEW),
    ([FOOD], None, ONE, "No.", NEW),
    ([FOOD], None, ONE, "Something new.", NEW),
    ([FOOD], None, ONE, "I want to build a website for my salon", NEW),
    ([FOOD], None, ONE, "mujhe naya app banana hai", NEW),
    ([FOOD], None, ONE, "नहीं, कुछ नया बनाना है", NEW),
    ([FOOD], None, ONE, "Hello? Can you hear me?", None),
    ([FOOD, GYM], None, TWO, "The second one", 1),
    ([FOOD, GYM], None, TWO, "जिम वाला", 1),
    ([FOOD, GYM], None, TWO, "Hi, how are you?", None),
    ([FOOD, GYM], None, TWO, "Neither, it's a new one", NEW),
    ([FOOD, GYM], 0, ASK, "I want to build a new app", NEW),
    ([FOOD], 0, ASK, "No, I want to build another project", NEW),
    ([FOOD], 0, ASK, "Actually leave this, mujhe ek naya app banana hai", NEW),
    ([FOOD], 0, ASK, "मुझे एक दूसरा प्रोजेक्ट discuss करना है", NEW),
    ([FOOD, GYM], 0, ASK, "Let's go back to the gym website", 1),
    ([FOOD], 0, ASK, "Around 75000 rupees", None),
    ([FOOD], 0, ASK, "I have a new idea for the app, add live chat", None),
    ([FOOD], 0, ASK, "We also need a separate admin website for restaurants", None),
    ([FOOD], 0, ASK, "It should work like Swiggy", None),
    ([FOOD], 0, ASK, "Actually make it a web application instead", None),
    ([FOOD], 0, ASK, "What is an API?", None),
    ([FOOD], 0, ASK, "No, not a new app, the same one", None),
    ([FOOD], 0, ASK, "इसमें एक नया feature चाहिए", None),
    ([FOOD], 0, ASK, "Our old app is slow, so we want a new app to replace it", None),
    ([FOOD], 0, ASK, "I want to make another app", NEW),
    ([FOOD], 0, ASK, "Okay now I've got one more thing to build, a portfolio site", NEW),
    ([FOOD], 0, ASK, "ek aur app banwana hai mujhe, alag wala", NEW),
    ([FOOD], 0, ASK, "Can we also build an iPhone version?", None),
    ([FOOD], 0, ASK, "Change the name to QuickBite", None),
    ([FOOD], 0, ASK, "Delivery riders will need their own app too", None),
    ([FOOD], 0, ASK, "naya budget 80000 hai", None),
]
# The LLM's answers can vary, so each case runs more than once.
REPEATS = 3


async def main():
    router = ProjectRouter()
    limit = asyncio.Semaphore(7)

    async def check(projects, current, relay, caller, expected):
        async with limit:
            start = asyncio.get_running_loop().time()
            try:
                answer = await router.route(
                    projects, current,
                    [{"role": "assistant", "content": relay}],
                    [{"role": "user", "content": caller}],
                )
            except Exception as error:
                answer = repr(error)
            seconds = asyncio.get_running_loop().time() - start
        # Naming the current project means the same as no change.
        if current is not None and answer == current:
            answer = None
        return answer == expected, answer, expected, caller, seconds

    results = await asyncio.gather(*(check(*case) for case in CASES * REPEATS))
    for passed, answer, expected, caller, _ in results:
        if not passed:
            print(f"FAILED {caller!r}: expected {expected}, got {answer}")
    times = sorted(result[-1] for result in results)
    print(f"{sum(r[0] for r in results)}/{len(results)} passed")
    print(f"Cost per check: ${router.cost / len(results):.6f}")
    print(f"Typical check: {times[len(times) // 2]:.2f}s, slowest {times[-1]:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())
