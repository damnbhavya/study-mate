# studymate main application
# multi-agent learning assistant

import asyncio
import os
from datetime import datetime
from typing import Dict, Any

# Import our agents and services
from agents.topic_breakdown_agent import topic_breakdown_agent
from agents.quiz_generator_agent import quiz_generator_agent
from agents.study_plan_agent import study_plan_agent

from services.session_manager import session_service
from services.memory_manager import memory_service

from tools.study_tools import study_tools
from utils.simple_logger import study_logger, set_logger_mode


class StudyMateRunner:

    def __init__(self):
        self.session_service = session_service
        self.memory_service = memory_service
        self.study_tools = study_tools

        self.session_service.add_callback(self._save_session_to_memory)

        print("StudyMate initialized")
        print("Multi-agent learning system ready")
        print("- topic analysis")
        print("- quiz generation")
        print("- study planning")

    def _save_session_to_memory(self, session_data) -> None:
        """Callback to automatically save session data to memory."""
        try:
            # Save session to long-term memory
            memory_key = f"session_{session_data.session_id}"
            self.memory_service.save(
                key=memory_key,
                value=session_data.to_dict(),
                tags=["session", "study_history"],
                metadata={
                    "category": "sessions",
                    "user_id": session_data.user_id,
                    "created_at": session_data.created_at.isoformat()
                },
                user_id=session_data.user_id
            )

            # Also save conversation history separately for easy retrieval
            if session_data.conversation_history:
                conversation_key = f"conversation_{session_data.session_id}"
                self.memory_service.save(
                    key=conversation_key,
                    value=session_data.conversation_history,
                    tags=["conversation", "history"],
                    metadata={
                        "category": "conversations",
                        "user_id": session_data.user_id,
                        "session_id": session_data.session_id
                    },
                    user_id=session_data.user_id
                )

        except Exception as e:
            study_logger.logger.error(f"Failed to save session to memory: {e}")

    async def run_study_session(self, user_input: str, user_id: str = "default_user") -> Dict[str, Any]:
        """
        Run a complete study session with all three agents.

        Args:
            user_input (str): User's study request
            user_id (str): User identifier

        Returns:
            Dict containing results from all agents and session info
        """
        study_logger.reset_metrics()

        # Create new session
        session_id = self.session_service.create_session(
            user_id=user_id,
            initial_context={"topic_request": user_input}
        )

        try:
            # Extract topic from user input
            topic = self._extract_topic(user_input)

            # Add initial message to session
            self.session_service.add_message(session_id, {
                "role": "user",
                "content": user_input,
                "timestamp": datetime.now().isoformat()
            })

            # Step 1: Topic Breakdown Agent
            topic_result = await topic_breakdown_agent.process_topic(
                topic=topic,
                user_id=user_id,
                context={"session_id": session_id}
            )

            if not topic_result.get("success"):
                raise Exception(f"Topic breakdown failed: {topic_result.get('error')}")

            # Update session with topic breakdown
            self.session_service.update_agent_state(
                session_id, "topic_breakdown", topic_result
            )

            # Step 2: Quiz Generator Agent
            quiz_result = await quiz_generator_agent.generate_quiz(
                topic=topic,
                subtopics=topic_result.get("subtopics"),
                user_id=user_id,
                context={"session_id": session_id}
            )

            if not quiz_result.get("success"):
                raise Exception(f"Quiz generation failed: {quiz_result.get('error')}")

            # Update session with quiz data
            self.session_service.update_agent_state(
                session_id, "quiz_generator", quiz_result
            )

            # Step 3: Study Plan Agent (uses outputs from both previous agents)
            plan_result = await study_plan_agent.create_study_plan(
                topic=topic,
                subtopics=topic_result.get("subtopics"),
                quiz_result=quiz_result,
                user_id=user_id,
                context={"session_id": session_id}
            )

            if not plan_result.get("success"):
                raise Exception(f"Study plan creation failed: {plan_result.get('error')}")

            # Update session with final plan
            self.session_service.update_agent_state(
                session_id, "study_plan", plan_result
            )

            # Add final response to session
            final_response = self._create_final_response(topic_result, quiz_result, plan_result)
            self.session_service.add_message(session_id, {
                "role": "assistant",
                "content": final_response,
                "timestamp": datetime.now().isoformat(),
                "metadata": {
                    "agents_used": ["topic_breakdown", "quiz_generator", "study_plan"],
                    "success": True
                }
            })

            # Session will be automatically saved to memory via callback

            # Calculate completion score
            completion_score = study_logger.metrics.calculate_completion_score()

            # Return complete results
            return {
                "session_id": session_id,
                "topic": topic,
                "user_input": user_input,
                "topic_breakdown": topic_result,
                "quiz_generation": quiz_result,
                "study_plan": plan_result,
                "final_response": final_response,
                "success": True,
                "completion_score": study_logger.metrics.calculate_completion_score()
            }

        except Exception as e:
            error_message = f"Study session failed: {str(e)}"
            study_logger.logger.error(error_message)

            # Add error to session
            self.session_service.add_message(session_id, {
                "role": "assistant",
                "content": error_message,
                "timestamp": datetime.now().isoformat(),
                "metadata": {"error": True}
            })

            return {
                "session_id": session_id,
                "topic": topic if 'topic' in locals() else "Unknown",
                "error": str(e),
                "success": False
            }

    def _extract_topic(self, user_input: str) -> str:
        """Extract the main topic from user input."""
        # Simple topic extraction - look for key phrases
        user_input_lower = user_input.lower()

        # Common topic patterns
        patterns = [
            "learn about ",
            "study ",
            "help me with ",
            "understand ",
            "explain ",
            "teach me "
        ]

        for pattern in patterns:
            if pattern in user_input_lower:
                topic_start = user_input_lower.find(pattern) + len(pattern)
                remaining = user_input[topic_start:].strip()
                # Extract until punctuation or common stop words
                stop_words = [" for ", " in ", " exam", " test", " quiz", " please", " thanks"]
                topic_end = len(remaining)
                for stop in stop_words:
                    if stop in remaining.lower():
                        topic_end = min(topic_end, remaining.lower().find(stop))
                return remaining[:topic_end].strip()

        # If no pattern found, try to extract key terms
        words = user_input.split()
        # Remove common non-topic words
        filtered_words = [w for w in words if w.lower() not in
                         ['i', 'want', 'to', 'learn', 'about', 'study', 'help', 'me', 'with', 'please', 'thanks']]

        if filtered_words:
            # Return first few words as topic
            return ' '.join(filtered_words[:3])

        return "General Study Topic"

    def _create_final_response(self, topic_result: Dict[str, Any],
                              quiz_result: Dict[str, Any],
                              plan_result: Dict[str, Any]) -> str:
        """Create a comprehensive final response."""
        response_parts = []

        response_parts.append(f"COMPLETE STUDY PLAN FOR: {topic_result.get('topic', 'Your Topic')}")
        response_parts.append("=" * 50)

        # Topic breakdown summary
        if topic_result.get("success"):
            response_parts.append(f"\nTOPIC BREAKDOWN ({topic_result.get('total_subtopics', 0)} subtopics):")
            for i, subtopic in enumerate(topic_result.get("subtopics", []), 1):
                response_parts.append(f"{i}. {subtopic.get('title', '')}")

        # Quiz summary
        if quiz_result.get("success"):
            response_parts.append(f"\nQUIZ READY ({quiz_result.get('total_questions', 0)} questions):")
            dist = quiz_result.get('difficulty_distribution', {})
            response_parts.append(f"   Difficulty: Easy({dist.get('Easy', 0)}) Medium({dist.get('Medium', 0)}) Hard({dist.get('Hard', 0)})")
            response_parts.append(f"   Estimated Time: {quiz_result.get('recommended_study_time', 0)} minutes")

        # Study plan summary
        if plan_result.get("success"):
            response_parts.append(f"\n7-DAY STUDY SCHEDULE:")
            response_parts.append(f"   Total Study Time: {plan_result.get('total_study_time_minutes', 0)} minutes")
            schedule = plan_result.get('study_schedule', [])
            for day in schedule[:3]:  # Show first 3 days
                response_parts.append(f"   {day.get('day_name', '')}: {day.get('total_time_minutes', 0)} min")
            if len(schedule) > 3:
                response_parts.append("   ... (full schedule available)")

        response_parts.append("\nYou're ready to start learning! Check your detailed study plan above.")
        response_parts.append("Tip: Follow the schedule and use active recall techniques for best results.")

        return "\n".join(response_parts)

    async def interactive_mode(self) -> None:
        """Run StudyMate in interactive mode for user questions."""
        set_logger_mode(silent=True)

        print("Welcome to StudyMate Interactive Learning!")
        print("Ask me anything you'd like to study and I'll create a personalized plan")
        print("\nType 'quit' or 'exit' to end the session\n")

        while True:
            try:
                user_input = input("What would you like to study? ")

                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\nThanks for using StudyMate!")
                    break

                if not user_input.strip():
                    print("Please enter a study topic.")
                    continue

                print("\n" + "=" * 50)

                # Run study session
                result = await self.run_study_session(user_input, "interactive_user")

                print("\n" + "=" * 50 + "\n")

            except KeyboardInterrupt:
                print("\n\nThanks for using StudyMate!")
                break
            except Exception as e:
                print(f"\nAn error occurred: {str(e)}")
                print("Please try again with a different topic or check your configuration.\n")


async def main():
    """Main demonstration function."""
    print("StudyMate Learning Assistant")
    print("Built with Gemini AI")
    print("=" * 40)

    # Initialize the StudyMate system
    runner = StudyMateRunner()

    # Ask user what they want to do
    print("\nSTUDYMATE MENU")
    print("=" * 30)
    print("1. Interactive Mode - Ask your own questions")
    print("2. Quick Test - Single topic test")
    print("=" * 30)

    while True:
        choice = input("Choose an option (1-2) or 'q' to quit: ").strip()

        if choice == '1':
            # Interactive mode
            await runner.interactive_mode()
            break
        elif choice == '2':
            # Quick test mode
            await run_quick_test(runner)
            break
        elif choice.lower() in ['q', 'quit', 'exit']:
            print("Goodbye!")
            break
        else:
            print("Please enter 1, 2, or 'q'")


async def run_quick_test(runner):
    """Run a quick single-topic test."""
    print("\nQUICK TEST MODE")
    print("=" * 30)

    topic = input("Enter a topic to study (e.g., 'Python functions'): ").strip()

    if not topic:
        print("No topic entered. Returning to menu.")
        return

    user_id = input("Your name (or press Enter for 'test_user'): ").strip() or "test_user"

    print(f"\nTesting with topic: '{topic}'")
    print("Processing...")

    # Enable output for quick test mode
    set_logger_mode(quiet=False, silent=False)

    try:
        result = await runner.run_study_session(f"Help me study {topic}", user_id)

        if result.get('success'):
            print(f"\nTEST COMPLETED!")
            print(f"Score: {result.get('completion_score', 0):.1f}/100")
            print("Check the detailed output above for your complete study plan!")
        else:
            print(f"\nTest failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"\n❌ Test error: {e}")

    input("\nPress Enter to continue...")


if __name__ == "__main__":
    # Set up environment (in a real implementation, you would load from .env)
    print("starting studymate...")

    # Run the interactive StudyMate system
    asyncio.run(main())