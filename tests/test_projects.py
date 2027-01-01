"""Offline project routing and memory isolation tests."""

import asyncio
import os

os.environ.setdefault("OPENROUTER_API_KEY", "test")

from pipecat.frames.frames import LLMContextFrame
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.frame_processor import FrameDirection

from bot import save_projects
from memory.project_router import NEW
from memory.projects import GREETING, create_greeting
from memory.stm_processor import STMProcessor
from working_memory import WorkingMemory


def memory(**fields):

    blank = {
        name: [] if "list" in str(field.annotation) else None
        for name, field in WorkingMemory.model_fields.items()
    }

    return WorkingMemory(**{**blank, **fields})


FOOD = (
    "food-id",
    memory(
        project="Food Delivery App",
        budget="50000 rupees"
    )
)

GYM = (
    "gym-id",
    memory(objective="Build a gym booking app")
)


class FakeRouter:

    def __init__(self, answers):

        self.answers = answers
        self.calls = []

    async def route(
        self,
        projects,
        current,
        conversation,
        latest
    ):

        caller = [
            message["content"]
            for message in latest
            if message["role"] == "user"
        ]

        self.calls.append(caller)

        answer = self.answers.get(caller[-1])

        if isinstance(answer, Exception):
            raise answer

        return answer


def call(saved, turns, answers, finish=True):
    """Simulate a conversation without actual routing API calls."""

    async def run():

        stm = STMProcessor(
            saved_projects=saved,
            router=FakeRouter(answers)
        )

        stm.create_task = (
            lambda coroutine: asyncio.create_task(coroutine)
        )

        async def cancel(task):
            task.cancel()

        stm.cancel_task = cancel

        messages = [
            {"role": "assistant", "content": "Hi"}
        ]

        for turn in turns:

            messages.append({
                "role": "user",
                "content": turn
            })

            await stm.follow_project(messages)

            messages.append({
                "role": "assistant",
                "content": "ok"
            })

        if finish:
            await stm.finish(messages)

        return stm, messages

    return asyncio.run(run())


def said(project, messages):

    return [
        message["content"]
        for message in project.messages(messages)
        if message["role"] == "user"
    ]


# TEST 1: Continue an existing project.

def test_continues_the_saved_project():

    stm, messages = call(
        [FOOD, GYM],
        ["yes the food one", "budget 75000"],
        {"yes the food one": 0}
    )

    [project] = stm.call_projects()

    assert project.id == "food-id"

    assert project.memory.memory.budget == "50000 rupees"

    assert said(project, messages) == [
        "yes the food one",
        "budget 75000"
    ]


# TEST 2: New project does not modify existing project memory.

def test_new_project_leaves_the_saved_one_alone():

    stm, _ = call(
        [FOOD],
        ["a new app"],
        {"a new app": NEW}
    )

    [project] = stm.call_projects()

    assert project.id not in (None, "food-id")

    assert project.memory.memory is None


# TEST 3: Wait until the client identifies the project.

def test_keeps_asking_until_it_knows():

    stm, messages = call(
        [FOOD],
        ["hello", "the food app"],
        {"the food app": 0}
    )

    [project] = stm.call_projects()

    assert project.id == "food-id"

    assert said(project, messages) == [
        "hello",
        "the food app"
    ]


# TEST 4: An unresolved initial selection does not overwrite saved projects.

def test_never_knowing_or_failing_saves_as_new():

    for answer in (
        None,
        RuntimeError("down")
    ):

        stm, _ = call(
            [FOOD],
            ["hmm"],
            {"hmm": answer}
        )

        [project] = stm.call_projects()

        assert project.id not in (None, "food-id")


# TEST 5: Switch projects and return to the original project.

def test_switches_during_the_call_and_back():

    stm, messages = call(
        [FOOD],
        [
            "food",
            "add chat",
            "no, a new app",
            "for gyms",
            "back to food",
            "add maps"
        ],
        {
            "food": 0,
            "no, a new app": NEW,
            "back to food": 0
        }
    )

    food, new = stm.call_projects()

    assert food.id == "food-id"

    assert said(food, messages) == [
        "food",
        "add chat",
        "back to food",
        "add maps"
    ]

    assert said(new, messages) == [
        "no, a new app",
        "for gyms"
    ]


# TEST 6: Switch projects during the final turn.

def test_switch_in_the_last_message():

    stm, messages = call(
        [FOOD],
        ["food", "a new app"],
        {
            "food": 0,
            "a new app": NEW
        }
    )

    assert [
        said(project, messages)
        for project in stm.call_projects()
    ] == [
        ["food"],
        ["a new app"]
    ]


# TEST 7: Repeating a new project announcement does not create duplicates.

def test_repeating_that_it_is_new_does_not_split_it():

    stm, _ = call(
        [FOOD],
        ["something new", "a gym app"],
        {
            "something new": NEW,
            "a gym app": NEW
        }
    )

    assert len(stm.call_projects()) == 1


# TEST 8: Handle first-time callers without saved projects.

def test_first_time_caller():

    stm, messages = call(
        [],
        ["food app", "a new app"],
        {
            "food app": NEW,
            "a new app": NEW
        }
    )

    assert [
        said(project, messages)
        for project in stm.call_projects()
    ] == [
        ["food app"],
        ["a new app"]
    ]


# TEST 9: Retry failed routing decisions.

def test_failed_check_is_retried():

    stm, messages = call(
        [FOOD],
        ["food", "x", "y"],
        {
            "food": 0,
            "x": RuntimeError("down"),
            "y": None
        }
    )

    # No unclassified user messages should remain.
    assert not any(
        message["role"] == "user"
        for message in messages[stm.checked:]
    )

    # Verify that the failed message was actually retried.
    assert stm.router.calls[-1] == ["x", "y"]

    assert len(stm.call_projects()) == 1


# TEST 10: Save each project under its own project and call ID.

def test_each_project_is_saved_under_its_own_id():

    stm, messages = call(
        [FOOD],
        ["food", "a new app"],
        {
            "food": 0,
            "a new app": NEW
        }
    )

    saved = []

    class Graph:

        def save_final_memory(
            self,
            client_id,
            project_id,
            call_id,
            memory
        ):

            saved.append((
                project_id,
                call_id,
                memory.project
            ))

    for project, name in zip(
        stm.call_projects(),
        ["Food", "Gym"]
    ):

        async def finalize(transcript, name=name):
            return memory(project=name)

        project.memory.finalize = finalize

    asyncio.run(
        save_projects(
            stm.call_projects(),
            messages,
            graph_manager=Graph(),
            client_id="c",
            call_id="call"
        )
    )

    assert saved[0] == (
        "food-id",
        "call",
        "Food"
    )

    assert saved[1][0] not in (None, "food-id")

    assert saved[1][1] != "call"

    assert saved[1][2] == "Gym"


# TEST 11: Generate appropriate greetings for returning and new clients.

def test_greeting():

    assert create_greeting([]) == GREETING

    assert (
        "continuing the Food Delivery App, or is this something new?"
        in create_greeting([FOOD[1]])
    )

    assert (
        "the Food Delivery App, the gym booking app, or"
        in create_greeting([
            FOOD[1],
            GYM[1]
        ])
    )

    assert (
        "another of your projects, or"
        in create_greeting([
            FOOD[1],
            GYM[1],
            GYM[1].model_copy(
                update={"project": "QuickBite"}
            )
        ])
    )

    assert (
        "the project we talked about, or"
        in create_greeting([
            memory(objective="दुकान")
        ])
    )


# TEST 12: Prevent old project context from entering the first reply.

def test_first_response_uses_new_project():

    async def run():

        stm = STMProcessor(
            saved_projects=[FOOD],
            router=FakeRouter({
                "food": 0,
                "a new app": NEW
            })
        )

        captured_frames = []

        async def capture(frame, direction):
            captured_frames.append(frame)

        stm.push_frame = capture

        messages = [
            {
                "role": "user",
                "content": "food"
            }
        ]

        # Select the existing food delivery project.
        await stm.process_frame(
            LLMContextFrame(
                context=LLMContext(
                    messages=list(messages)
                )
            ),
            FrameDirection.DOWNSTREAM
        )

        assert stm.current.id == "food-id"

        original_context = str(
            captured_frames[-1].context.messages
        )

        assert "50000 rupees" in original_context

        # The client switches to a different project.
        messages.extend([
            {
                "role": "assistant",
                "content": "Which payment gateway do you want?"
            },
            {
                "role": "user",
                "content": "a new app"
            }
        ])

        await stm.process_frame(
            LLMContextFrame(
                context=LLMContext(
                    messages=list(messages)
                )
            ),
            FrameDirection.DOWNSTREAM
        )

        active_context = str(
            captured_frames[-1].context.messages
        )

        # Verify the project switched before inference.
        assert stm.current.id not in (None, "food-id")

        # Verify previous project information is absent.
        assert "Food Delivery App" not in active_context

        assert "50000 rupees" not in active_context

        assert "Which payment gateway" not in active_context

        # Verify the new user message remains available.
        assert "a new app" in active_context

    asyncio.run(run())
def test_router_failure_does_not_leak_context():

    async def run():

        stm = STMProcessor(
            saved_projects=[FOOD],
            router=FakeRouter({
                "food": 0,
                "a new app": RuntimeError("Router unavailable"),
                "yes, new project": NEW
            })
        )

        captured_frames = []

        async def capture(frame, direction):
            captured_frames.append(frame)

        stm.push_frame = capture

        messages = [
            {"role": "user", "content": "food"}
        ]

        async def send():

            await stm.process_frame(
                LLMContextFrame(
                    context=LLMContext(
                        messages=list(messages)
                    )
                ),
                FrameDirection.DOWNSTREAM
            )

            return str(
                captured_frames[-1].context.messages
            )

        # Select the original project.
        await send()

        assert stm.current.id == "food-id"

        # Simulate router failure during a project switch.
        messages.extend([
            {
                "role": "assistant",
                "content": "Which payment gateway?"
            },
            {
                "role": "user",
                "content": "a new app"
            }
        ])

        context = await send()

        assert stm.routing_failed is True
        assert "Food Delivery App" not in context
        assert "50000 rupees" not in context
        assert "Which payment gateway?" not in context

        # Retry successfully on the next turn.
        messages.extend([
            {
                "role": "assistant",
                "content": "Is this a different project?"
            },
            {
                "role": "user",
                "content": "yes, new project"
            }
        ])

        context = await send()

        assert stm.routing_failed is False
        assert stm.current.id not in (None, "food-id")
        assert "50000 rupees" not in context

    asyncio.run(run())

def test_unresolved_messages_not_saved_to_old_project():

    stm, messages = call(
        [FOOD],
        [
            "food",
            "a new app"
        ],
        {
            "food": 0,
            "a new app": RuntimeError("Router unavailable")
        }
    )

    [project] = stm.call_projects()

    assert project.id == "food-id"

    # Unclassified messages must not enter the old project.
    assert said(project, messages) == ["food"]

    # Full conversation still retains the message.
    assert any(
        message["content"] == "a new app"
        for message in messages
    )
from unittest.mock import patch
from pipecat.frames.frames import Frame
from reply_reminder import ReplyReminder

def test_reminder_resets_when_project_changes():

    async def run():

        with patch("reply_reminder.SkippedQuestionChecker"):

            reminder = ReplyReminder(
                project_id_getter=lambda: "gym-id"
            )

            reminder._last_project_id = "food-id"

            reminder._skipped_question = (
                "Which payment gateway?"
            )

            reminder._follow_up_after = "Previous response"
            reminder._asked_twice = "Previous question"

            captured_frames = []

            async def capture(frame, direction):
                captured_frames.append(frame)

            reminder.push_frame = capture

            frame = LLMContextFrame(
                context=LLMContext(
                    messages=[
                        {
                            "role": "user",
                            "content": "I want a gym app"
                        }
                    ]
                )
            )

            await reminder.process_frame(
                frame,
                FrameDirection.DOWNSTREAM
            )

            context = captured_frames[-1].context.messages

            assert reminder._last_project_id == "gym-id"

            assert reminder._skipped_question is None
            assert reminder._follow_up_after is None
            assert reminder._asked_twice is None

            assert "Which payment gateway?" not in str(context)

            # System reminders should still be injected.
            assert any(
                message["role"] == "system"
                for message in context
            )

            # Non-LLM frames must pass through without crashing.
            other_frame = Frame()

            await reminder.process_frame(
                other_frame,
                FrameDirection.DOWNSTREAM
            )

            assert captured_frames[-1] is other_frame

    asyncio.run(run())

if __name__ == "__main__":

    passed = 0
    failed = 0

    for name, test in list(globals().items()):

        if not name.startswith("test_"):
            continue

        try:

            test()

            passed += 1

            print(f"[PASS] {name}")

        except Exception as error:

            failed += 1

            print(f"[FAIL] {name}: {error!r}")

    print("\n========== PROJECT TEST REPORT ==========")

    print(f"Total Tests: {passed + failed}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    total = passed + failed

    pass_rate = (
        passed / total * 100
        if total
        else 0
    )

    print(f"Pass Rate: {pass_rate:.2f}%")
    print("=========================================")

    if failed:
        raise SystemExit(1)