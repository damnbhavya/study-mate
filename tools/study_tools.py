# learning tools and utilities

import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
from utils.simple_logger import study_logger


@dataclass
class LearningNote:
    topic: str
    note_text: str
    timestamp: datetime
    user_id: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "note_text": self.note_text,
            "timestamp": self.timestamp.isoformat(),
            "user_id": self.user_id
        }


@dataclass
class StudySession:
    """Data model for study sessions."""
    topic: str
    subtopics: List[str]
    questions_attempted: int
    duration_minutes: int
    performance_score: float
    timestamp: datetime

    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "subtopics": self.subtopics,
            "questions_attempted": self.questions_attempted,
            "duration_minutes": self.duration_minutes,
            "performance_score": self.performance_score,
            "timestamp": self.timestamp.isoformat()
        }


class StudyTools:
    """Collection of custom tools for StudyMate agents."""

    def __init__(self):
        # In-memory storage for learning notes and study history
        self.learning_notes: Dict[str, List[LearningNote]] = {}
        self.study_history: Dict[str, List[StudySession]] = {}
        self.user_preferences: Dict[str, Dict[str, Any]] = {}

    def save_learning_note(self, topic: str, note_text: str, user_id: str = "default_user") -> Dict[str, Any]:
        """
        Tool: Save a learning note for a specific topic.

        Args:
            topic (str): The topic/subject of the note
            note_text (str): The actual note content
            user_id (str): User identifier

        Returns:
            Dict containing success status and note ID
        """
        try:
            # Create learning note
            note = LearningNote(
                topic=topic,
                note_text=note_text,
                timestamp=datetime.now(),
                user_id=user_id
            )

            # Store in memory
            if user_id not in self.learning_notes:
                self.learning_notes[user_id] = []

            self.learning_notes[user_id].append(note)

            # Log the operation
            study_logger.log_memory_operation(
                operation="SAVE",
                key=f"learning_note_{topic}",
                success=True,
                data_size=len(note_text)
            )

            result = {
                "success": True,
                "message": f"Learning note saved for topic: {topic}",
                "note_id": len(self.learning_notes[user_id]) - 1,
                "timestamp": note.timestamp.isoformat()
            }

            study_logger.log_tool_call("save_learning_note", {
                "topic": topic,
                "note_length": len(note_text),
                "user_id": user_id
            }, result)

            return result

        except Exception as e:
            error_result = {
                "success": False,
                "message": f"Failed to save learning note: {str(e)}",
                "error": str(e)
            }

            study_logger.log_memory_operation(
                operation="SAVE",
                key=f"learning_note_{topic}",
                success=False
            )

            study_logger.log_tool_call("save_learning_note", {
                "topic": topic,
                "user_id": user_id
            }, error_result)

            return error_result

    def retrieve_learning_history(self, user_id: str = "default_user", topic_filter: Optional[str] = None) -> Dict[str, Any]:
        """
        Tool: Retrieve previous learning history for a user.

        Args:
            user_id (str): User identifier
            topic_filter (str, optional): Filter results by topic

        Returns:
            Dict containing learning notes and study sessions
        """
        try:
            # Retrieve learning notes
            user_notes = self.learning_notes.get(user_id, [])
            user_sessions = self.study_history.get(user_id, [])

            # Apply topic filter if provided
            if topic_filter:
                user_notes = [note for note in user_notes if topic_filter.lower() in note.topic.lower()]
                user_sessions = [session for session in user_sessions if topic_filter.lower() in session.topic.lower()]

            # Format response
            formatted_notes = [note.to_dict() for note in user_notes]
            formatted_sessions = [session.to_dict() for session in user_sessions]

            result = {
                "success": True,
                "user_id": user_id,
                "total_notes": len(formatted_notes),
                "total_sessions": len(formatted_sessions),
                "learning_notes": formatted_notes[-5:],  # Return last 5 notes
                "study_sessions": formatted_sessions[-3:],  # Return last 3 sessions
                "topic_filter": topic_filter
            }

            study_logger.log_memory_operation(
                operation="RETRIEVE",
                key=f"learning_history_{user_id}",
                success=True,
                data_size=len(json.dumps(result))
            )

            study_logger.log_tool_call("retrieve_learning_history", {
                "user_id": user_id,
                "topic_filter": topic_filter
            }, f"Found {len(formatted_notes)} notes and {len(formatted_sessions)} sessions")

            return result

        except Exception as e:
            error_result = {
                "success": False,
                "message": f"Failed to retrieve learning history: {str(e)}",
                "error": str(e),
                "user_id": user_id
            }

            study_logger.log_memory_operation(
                operation="RETRIEVE",
                key=f"learning_history_{user_id}",
                success=False
            )

            study_logger.log_tool_call("retrieve_learning_history", {
                "user_id": user_id,
                "topic_filter": topic_filter
            }, error_result)

            return error_result

    def calculate_study_time(self, num_questions: int, difficulty_level: str = "medium", user_preferences: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Tool: Calculate recommended study duration based on number of questions and difficulty.

        Args:
            num_questions (int): Number of quiz questions
            difficulty_level (str): Difficulty level (easy, medium, hard)
            user_preferences (dict, optional): User's study preferences

        Returns:
            Dict containing recommended study time and breakdown
        """
        try:
            # Base time per question in minutes
            time_per_question = {
                "easy": 2,
                "medium": 3,
                "hard": 5
            }

            # Get base time
            base_time = time_per_question.get(difficulty_level.lower(), 3)

            # Calculate total study time
            question_time = num_questions * base_time
            review_time = question_time * 0.3  # 30% additional time for review
            total_study_time = int(question_time + review_time)

            # Apply user preferences if available
            if user_preferences and "study_pace" in user_preferences:
                pace_multiplier = {
                    "fast": 0.8,
                    "normal": 1.0,
                    "slow": 1.3
                }.get(user_preferences["study_pace"], 1.0)

                total_study_time = int(total_study_time * pace_multiplier)

            # Break down into sessions
            sessions = []
            if total_study_time <= 30:
                sessions = [{"session": 1, "duration": total_study_time, "type": "single_session"}]
            elif total_study_time <= 60:
                sessions = [
                    {"session": 1, "duration": total_study_time // 2, "type": "study"},
                    {"session": 2, "duration": total_study_time - total_study_time // 2, "type": "review"}
                ]
            else:
                # Multiple sessions for longer study times
                session_count = (total_study_time + 29) // 30  # Round up to 30-minute sessions
                session_duration = total_study_time // session_count

                for i in range(session_count):
                    sessions.append({
                        "session": i + 1,
                        "duration": session_duration,
                        "type": "study" if i < session_count - 1 else "review"
                    })

            result = {
                "success": True,
                "total_study_time_minutes": total_study_time,
                "total_study_time_hours": round(total_study_time / 60, 1),
                "num_questions": num_questions,
                "difficulty_level": difficulty_level,
                "time_breakdown": {
                    "question_time": question_time,
                    "review_time": int(review_time)
                },
                "recommended_sessions": sessions,
                "study_tips": [
                    f"Take 5-minute breaks between sessions",
                    f"Focus on {difficulty_level} difficulty concepts",
                    f"Review incorrect answers thoroughly"
                ]
            }

            study_logger.log_tool_call("calculate_study_time", {
                "num_questions": num_questions,
                "difficulty_level": difficulty_level,
                "has_preferences": user_preferences is not None
            }, f"{total_study_time} minutes total, {len(sessions)} sessions")

            return result

        except Exception as e:
            error_result = {
                "success": False,
                "message": f"Failed to calculate study time: {str(e)}",
                "error": str(e)
            }

            study_logger.log_tool_call("calculate_study_time", {
                "num_questions": num_questions,
                "difficulty_level": difficulty_level
            }, error_result)

            return error_result

    def generate_summary(self, topic_details: str, max_length: int = 200) -> Dict[str, Any]:
        """
        Tool: Generate a concise summary of topic details.

        Args:
            topic_details (str): Detailed topic information to summarize
            max_length (int): Maximum length of summary in characters

        Returns:
            Dict containing the generated summary and metadata
        """
        try:
            # Simple extractive summarization
            sentences = topic_details.replace('•', '.').split('.')
            sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

            # Score sentences based on key terms
            key_terms = ['important', 'key', 'main', 'primary', 'essential', 'fundamental',
                        'concept', 'principle', 'theory', 'law', 'formula', 'definition']

            sentence_scores = []
            for sentence in sentences:
                score = 0
                sentence_lower = sentence.lower()

                # Score based on key terms
                score += sum(1 for term in key_terms if term in sentence_lower)

                # Prefer sentences with numbers or formulas
                if any(char.isdigit() for char in sentence):
                    score += 1

                # Prefer shorter, concise sentences
                if 20 <= len(sentence) <= 100:
                    score += 1

                sentence_scores.append((sentence, score))

            # Sort by score and select top sentences
            sentence_scores.sort(key=lambda x: x[1], reverse=True)

            summary_parts = []
            current_length = 0

            for sentence, score in sentence_scores:
                if current_length + len(sentence) + 2 <= max_length:
                    summary_parts.append(sentence)
                    current_length += len(sentence) + 2  # +2 for '. '

                if len(summary_parts) >= 3:  # Limit to 3 key points
                    break

            summary = '. '.join(summary_parts)
            if summary and not summary.endswith('.'):
                summary += '.'

            # Calculate readability metrics
            word_count = len(summary.split())
            sentence_count = len(summary_parts)
            avg_sentence_length = word_count / max(sentence_count, 1)

            result = {
                "success": True,
                "original_length": len(topic_details),
                "summary_length": len(summary),
                "compression_ratio": round(len(summary) / len(topic_details), 2),
                "summary": summary,
                "metadata": {
                    "word_count": word_count,
                    "sentence_count": sentence_count,
                    "avg_sentence_length": round(avg_sentence_length, 1),
                    "key_points_extracted": len(summary_parts)
                }
            }

            study_logger.log_tool_call("generate_summary", {
                "original_length": len(topic_details),
                "max_length": max_length
            }, f"Generated {len(summary)} char summary ({result['compression_ratio']} compression)")

            return result

        except Exception as e:
            error_result = {
                "success": False,
                "message": f"Failed to generate summary: {str(e)}",
                "error": str(e)
            }

            study_logger.log_tool_call("generate_summary", {
                "original_length": len(topic_details) if topic_details else 0,
                "max_length": max_length
            }, error_result)

            return error_result

    def add_study_session(self, topic: str, subtopics: List[str], questions_attempted: int,
                         duration_minutes: int, performance_score: float, user_id: str = "default_user") -> None:
        """Add a completed study session to history."""
        session = StudySession(
            topic=topic,
            subtopics=subtopics,
            questions_attempted=questions_attempted,
            duration_minutes=duration_minutes,
            performance_score=performance_score,
            timestamp=datetime.now()
        )

        if user_id not in self.study_history:
            self.study_history[user_id] = []

        self.study_history[user_id].append(session)

    def get_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user study preferences."""
        return self.user_preferences.get(user_id, {
            "study_pace": "normal",
            "preferred_difficulty": "medium",
            "session_length": 30
        })

    def update_user_preferences(self, user_id: str, preferences: Dict[str, Any]) -> None:
        """Update user study preferences."""
        if user_id not in self.user_preferences:
            self.user_preferences[user_id] = {}

        self.user_preferences[user_id].update(preferences)


# Global tools instance
study_tools = StudyTools()