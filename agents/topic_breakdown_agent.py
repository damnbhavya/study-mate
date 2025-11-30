# topic analysis and breakdown functionality

from typing import Dict, Any, List, Optional
from utils.simple_logger import study_logger
from tools.study_tools import study_tools
from services.gemini_service import gemini_service


class TopicBreakdownAgent:

    def __init__(self):
        self.name = "TopicBreakdownAgent"
        self.instruction = ("Break down the provided topic into 3-4 key subtopics. "
                           "For each subtopic, provide a brief explanation and key learning points. "
                           "Format as a structured list.")

        study_logger.log_agent_initialization(self.name, self.instruction)
        self.tools = {
            "save_learning_note": study_tools.save_learning_note,
            "generate_summary": study_tools.generate_summary,
            "retrieve_learning_history": study_tools.retrieve_learning_history
        }

    async def process_topic(self, topic: str, user_id: str = "default_user",
                          context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            history = study_tools.retrieve_learning_history(user_id, topic)
            has_previous_experience = history.get("total_sessions", 0) > 0

            breakdown = await gemini_service.generate_topic_breakdown(topic, has_previous_experience)

            # Save the breakdown as learning notes
            for subtopic in breakdown["subtopics"]:
                note_text = f"Subtopic: {subtopic['title']} | Explanation: {subtopic['explanation']} | Key Points: {', '.join(subtopic['key_points'])}"
                study_tools.save_learning_note(
                    topic=f"{topic} - {subtopic['title']}",
                    note_text=note_text,
                    user_id=user_id
                )

            breakdown_text = self._format_breakdown_for_summary(breakdown)
            summary_result = study_tools.generate_summary(breakdown_text, max_length=150)

            result = {
                "agent": self.name,
                "topic": topic,
                "subtopics": breakdown["subtopics"],
                "summary": summary_result.get("summary", ""),
                "total_subtopics": len(breakdown["subtopics"]),
                "difficulty_level": breakdown["difficulty_level"],
                "estimated_study_time": breakdown["estimated_study_time"],
                "has_previous_experience": has_previous_experience,
                "context_used": context is not None,
                "success": True
            }

            response_text = self._format_response(result)
            study_logger.log_agent_response(
                agent_name=self.name,
                response=response_text,
                subtopics_found=len(breakdown["subtopics"])
            )

            study_logger.display_agent_content(self.name, response_text)

            return result

        except Exception as e:
            error_result = {
                "agent": self.name,
                "topic": topic,
                "error": str(e),
                "success": False
            }

            study_logger.log_agent_response(
                agent_name=self.name,
                response=f"Error processing topic: {str(e)}"
            )

            return error_result

    def _format_breakdown_for_summary(self, breakdown: Dict[str, Any]) -> str:
        """Format breakdown for summary generation."""
        summary_parts = []

        for subtopic in breakdown["subtopics"]:
            summary_parts.append(f"{subtopic['title']}: {subtopic['explanation']}")

        return " | ".join(summary_parts)

    def _format_response(self, result: Dict[str, Any]) -> str:
        """Format the response for logging and display."""
        if not result.get("success"):
            return f"Error: {result.get('error', 'Unknown error')}"

        response_lines = [f"TOPIC BREAKDOWN: {result['topic']}"]
        response_lines.append(f"Difficulty: {result['difficulty_level'].title()}")
        response_lines.append(f"Estimated Study Time: {result['estimated_study_time']} minutes")

        if result["has_previous_experience"]:
            response_lines.append("Previous experience detected - adjusted for advanced learning")

        response_lines.append("\nSUBTOPICS:")

        for i, subtopic in enumerate(result['subtopics'], 1):
            response_lines.append(f"\n{i}. {subtopic['title']}")
            response_lines.append(f"   Description: {subtopic['explanation']}")
            response_lines.append(f"   Key Points: {', '.join(subtopic['key_points'])}")

        if result.get('summary'):
            response_lines.append(f"\nSUMMARY: {result['summary']}")

        return "\n".join(response_lines)


# Global agent instance
topic_breakdown_agent = TopicBreakdownAgent()