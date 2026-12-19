
from langgraph.graph import StateGraph, START, END

from workflow.state import AssignmentReviewState

from agents.requirement_agent import requirement_agent
from agents.code_review_agent import code_review_agent
from agents.checking_agent import checking_agent
from agents.evaluation_agent import evaluation_agent
from agents.verification_agent import verification_agent


def build_review_graph():
    """
    Builds and compiles the assignment review workflow.
    """

    workflow = StateGraph(AssignmentReviewState)

    workflow.add_node("requirement_agent", requirement_agent)
    workflow.add_node("code_review_agent", code_review_agent)
    workflow.add_node("checking_agent", checking_agent)
    workflow.add_node("evaluation_agent", evaluation_agent)
    workflow.add_node("verification_agent", verification_agent)

    workflow.add_edge(START, "requirement_agent")
    workflow.add_edge("requirement_agent", "code_review_agent")
    workflow.add_edge("code_review_agent", "checking_agent")
    workflow.add_edge("checking_agent", "evaluation_agent")
    workflow.add_edge("evaluation_agent", "verification_agent")
    workflow.add_edge("verification_agent", END)

    return workflow.compile()


def run_review(
    repository_data: dict,
    assignment_description: str,
    criteria_description: str
) -> dict:
    """
    Runs the complete assignment review workflow.
    """

    graph = build_review_graph()

    initial_state = {
        "repository_data": repository_data,
        "assignment_description": assignment_description,
        "criteria_description": criteria_description
    }

    result = graph.invoke(initial_state)

    return result
