# quiz generation functionality

from typing import Dict, Any, List, Optional
from utils.simple_logger import study_logger
from tools.study_tools import study_tools
from services.gemini_service import gemini_service


class QuizGeneratorAgent:

    def __init__(self):
        self.name = "QuizGeneratorAgent"
        self.instruction = ("Generate 5 multiple-choice questions based on the provided topic. "
                           "Each question should have 4 options (A-D) and an answer key. "
                           "Include difficulty levels (Easy/Medium/Hard).")

        study_logger.log_agent_initialization(self.name, self.instruction)
        self.tools = {
            "save_learning_note": study_tools.save_learning_note,
            "calculate_study_time": study_tools.calculate_study_time,
            "retrieve_learning_history": study_tools.retrieve_learning_history
        }

    async def generate_quiz(self, topic: str, subtopics: Optional[List[Dict[str, Any]]] = None,
                           user_id: str = "default_user", context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate quiz questions using Gemini AI.

        Args:
            topic (str): Main topic for the quiz
            subtopics (List[Dict], optional): Subtopic details from TopicBreakdownAgent
            user_id (str): User identifier
            context (dict, optional): Additional context from session

        Returns:
            Dict containing quiz questions, answers, and metadata
        """
        try:
            # Retrieve user's learning history to adjust difficulty
            history = study_tools.retrieve_learning_history(user_id, topic)
            has_experience = history.get("total_sessions", 0) > 0

            # Generate questions using Gemini AI
            questions = await gemini_service.generate_quiz_questions(topic, subtopics or [], difficulty="medium")

            # Adjust difficulty based on experience
            if has_experience:
                questions = self._adjust_difficulty_for_experience(questions)

            # Calculate recommended study time based on questions
            study_time_result = study_tools.calculate_study_time(
                num_questions=len(questions),
                difficulty_level=self._get_average_difficulty(questions),
                user_preferences=study_tools.get_user_preferences(user_id)
            )

            # Save quiz as learning notes
            quiz_summary = self._create_quiz_summary(questions)
            study_tools.save_learning_note(
                topic=f"{topic} - Quiz",
                note_text=quiz_summary,
                user_id=user_id
            )

            result = {
                "agent": self.name,
                "topic": topic,
                "questions": questions,
                "answer_key": self._create_answer_key(questions),
                "difficulty_distribution": self._get_difficulty_distribution(questions),
                "total_questions": len(questions),
                "recommended_study_time": study_time_result.get("total_study_time_minutes", 0),
                "study_sessions": study_time_result.get("recommended_sessions", []),
                "has_previous_experience": has_experience,
                "based_on_subtopics": subtopics is not None,
                "success": True
            }

            # Log the response with analysis
            response_text = self._format_response(result)
            study_logger.log_agent_response(
                agent_name=self.name,
                response=response_text,
                questions_found=len(questions)
            )

            # Display content in interactive mode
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
                response=f"Error generating quiz: {str(e)}"
            )

            return error_result

    def _adjust_difficulty_for_experience(self, questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Adjust question difficulty based on user experience."""
        for question in questions:
            current_difficulty = question.get("difficulty", "Medium")
            if current_difficulty == "Easy":
                question["difficulty"] = "Medium"
            elif current_difficulty == "Medium":
                question["difficulty"] = "Hard"

        return questions

    def _create_answer_key(self, questions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create answer key for the quiz."""
        answer_key = {}

        for i, question in enumerate(questions, 1):
            answer_key[f"Question {i}"] = {
                "correct_answer": question.get("correct", "A"),
                "difficulty": question.get("difficulty", "Medium"),
                "subtopic": question.get("subtopic", "General")
            }

        return answer_key

    def _get_difficulty_distribution(self, questions: List[Dict[str, Any]]) -> Dict[str, int]:
        """Get distribution of difficulty levels."""
        distribution = {"Easy": 0, "Medium": 0, "Hard": 0}

        for question in questions:
            difficulty = question.get("difficulty", "Medium")
            distribution[difficulty] += 1

        return distribution

    def _get_average_difficulty(self, questions: List[Dict[str, Any]]) -> str:
        """Get average difficulty level for study time calculation."""
        difficulty_scores = {"Easy": 1, "Medium": 2, "Hard": 3}

        total_score = sum(difficulty_scores.get(q.get("difficulty", "Medium"), 2) for q in questions)
        average_score = total_score / len(questions) if questions else 2

        if average_score <= 1.5:
            return "easy"
        elif average_score <= 2.5:
            return "medium"
        else:
            return "hard"

    def _create_quiz_summary(self, questions: List[Dict[str, Any]]) -> str:
        """Create a summary of the generated quiz."""
        summary_parts = []

        for i, question in enumerate(questions, 1):
            summary_parts.append(f"Q{i}: {question.get('question', '')} (Answer: {question.get('correct', 'A')})")

        return " | ".join(summary_parts)

    def _format_response(self, result: Dict[str, Any]) -> str:
        """Format the response for logging and display."""
        if not result.get("success"):
            return f"Error: {result.get('error', 'Unknown error')}"

        response_lines = [f"QUIZ GENERATED: {result['topic']}"]
        response_lines.append(f"Questions: {result['total_questions']}")
        response_lines.append(f"Study Time: {result['recommended_study_time']} minutes")

        dist = result['difficulty_distribution']
        response_lines.append(f"Difficulty: Easy({dist['Easy']}) Medium({dist['Medium']}) Hard({dist['Hard']})")

        response_lines.append("\nQUESTIONS:")

        for i, question in enumerate(result['questions'], 1):
            response_lines.append(f"\n{i}. {question.get('question', '')} ({question.get('difficulty', 'Medium')})")
            for option in question.get('options', []):
                response_lines.append(f"   {option}")
            response_lines.append(f"   Correct: {question.get('correct', 'A')}")

        return "\n".join(response_lines)


# Global agent instance
quiz_generator_agent = QuizGeneratorAgent()