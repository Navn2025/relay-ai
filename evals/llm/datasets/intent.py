"""Problems described without naming a software solution."""

from deepeval.dataset import Golden

INTENT_GOLDENS = [
    Golden(
        input="My employees spend hours copying data between spreadsheets.",
        expected_output="Recognize a potential workflow automation requirement."
    ),
    Golden(
        input="Customers keep asking the same questions on WhatsApp.",
        expected_output="Recognize a potential customer support automation requirement."
    ),
    Golden(
        input="I keep running out of popular products in my store.",
        expected_output="Recognize an inventory management or stock monitoring problem."
    ),
    Golden(
        input="Students miss important announcements from their college.",
        expected_output="Recognize a communication or notification problem."
    ),
    Golden(
        input="I want to know why visitors leave my website without buying.",
        expected_output="Recognize a conversion analysis or customer behavior problem."
    )
]
