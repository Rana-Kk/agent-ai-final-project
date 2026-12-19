
import traceback

import streamlit as st
from app_errors import InvalidRepositoryURLError, UserFacingError
from services.gemini_service import ensure_gemini_configured
from services.report_service import generate_report
from github.repository import get_repository_data
from github.file_filter import (
    get_repository_source_files,
    require_source_files
)
from workflow.graph import run_review
from ui.report_view import render_report


st.set_page_config(
    page_title="AI Assignment Review Agent",
    page_icon="🤖",
    layout="wide"
)



from urllib.parse import urlparse


def parse_github_url(url):
    """Extract owner and repository name from a GitHub URL."""

    parsed_url = urlparse(url.strip())

    if parsed_url.hostname not in ["github.com", "www.github.com"]:
        raise InvalidRepositoryURLError(
            "Please enter a valid GitHub repository URL, for example "
            "https://github.com/username/repository"
        )

    parts = parsed_url.path.strip("/").split("/")

    # Links copied from the browser may continue with /tree/main/...
    if len(parts) < 2:
        raise InvalidRepositoryURLError(
            "Please enter a valid GitHub repository URL, for example "
            "https://github.com/username/repository"
        )

    owner, repo = parts[0], parts[1]

    if repo.endswith(".git"):
        repo = repo[:-4]

    if not owner or not repo:
        raise InvalidRepositoryURLError("Invalid GitHub repository URL.")

    return owner, repo



def main():
    st.title("🤖 AI-Powered Assignment Review Agent")

    st.write(
        "Analyze GitHub repositories and evaluate student "
        "assignments using AI."
    )

    st.divider()

    st.subheader("Assignment Information")

    repository_url = st.text_input(
        "GitHub Repository URL",
        placeholder="https://github.com/username/repository"
    )

    assignment_description = st.text_area(
        "Assignment Description",
        placeholder="Describe the assignment and its requirements...",
        height=200
    )

    criteria_description = st.text_area(
        "Evaluation Criteria",
        placeholder="Describe the evaluation criteria...",
        height=150
    )

    if st.button("Analyze Assignment", type="primary"):

        if not repository_url or not assignment_description or not criteria_description:
            st.warning("Please fill in all fields.")
            return

        st.session_state.pop("review_result", None)

        try:
            ensure_gemini_configured()

            owner, repo = parse_github_url(repository_url)

            with st.spinner("Reading GitHub repository..."):

                repository_data = get_repository_data(owner, repo)

                source_data = get_repository_source_files(
                    owner,
                    repo,
                    repository_data["project_structure"]
                )

                repository_data.update(source_data)

            require_source_files(repository_data)

            st.success(
                f"Repository loaded: {repository_data['repository']['full_name']}"
            )

            with st.spinner("AI agents are analyzing the assignment..."):

                result = run_review(
                    repository_data,
                    assignment_description,
                    criteria_description
                )

            st.success("Analysis completed!")

            st.session_state["review_result"] = result

        except UserFacingError as error:
            st.error(str(error))

        except Exception:
            st.error(
                "An unexpected error occurred while analyzing the "
                "repository. Please try again. If it keeps happening, "
                "send the technical details below to the developer."
            )

            with st.expander("Technical details"):
                st.code(traceback.format_exc(), language=None)


    if "review_result" in st.session_state:
        try:
            review_result = st.session_state["review_result"]

            report = generate_report(review_result)

            render_report(
                report,
                review_result.get("repository_data", {})
            )

        except Exception as error:
            st.error(f"Could not display the evaluation report: {error}")


if __name__ == "__main__":
    main()
