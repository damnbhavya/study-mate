# gemini ai integration service

import os
import google.generativeai as genai
from dotenv import load_dotenv
from typing import Dict, List, Any, Optional
import json
import asyncio
from utils.simple_logger import study_logger

# Load environment variables
load_dotenv()

class GeminiService:

    def __init__(self):
        self.api_key = os.getenv('GEMINI_API_KEY')
        self.model_name = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')

        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(self.model_name)

        study_logger.log_agent_initialization("GeminiService", f"Initialized with model: {self.model_name}")

    async def generate_topic_breakdown(self, topic: str, has_experience: bool = False) -> Dict[str, Any]:
        """Generate comprehensive topic breakdown using Gemini AI."""

        experience_level = "intermediate to advanced" if has_experience else "beginner to intermediate"

        prompt = f"""
        Create a comprehensive educational breakdown for the topic: "{topic}"

        Target audience: {experience_level} learners

        Please provide a JSON response with the following structure:
        {{
            "intro": "A compelling 2-3 sentence introduction explaining what {topic} is and why it's important",
            "subtopics": [
                {{
                    "title": "Subtopic name (specific and descriptive)",
                    "explanation": "2-3 sentence explanation of what this subtopic covers",
                    "key_points": ["point1", "point2", "point3", "point4", "point5"]
                }}
            ],
            "difficulty_level": "beginner|intermediate|advanced",
            "estimated_study_time": 60-120 (in minutes)
        }}

        Requirements:
        - Create 4 relevant, progressive subtopics that build upon each other
        - Each subtopic should be specific to {topic}, not generic
        - Key points should be concrete concepts, not vague terms
        - Tailor content appropriately for the experience level
        - Ensure educational value and practical relevance

        Return only the JSON response, no additional text.
        """

        try:
            response = await asyncio.to_thread(self.model.generate_content, prompt)

            # Extract JSON from response
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:-3]
            elif response_text.startswith('```'):
                response_text = response_text[3:-3]

            breakdown_data = json.loads(response_text)

            study_logger.log_agent_response("GeminiService", f"Generated topic breakdown for: {topic}")
            return breakdown_data

        except Exception as e:
            study_logger.log_agent_response("GeminiService", f"Error generating breakdown for {topic}: {str(e)}")
            # Fallback to basic structure
            return self._create_fallback_breakdown(topic, has_experience)

    async def generate_quiz_questions(self, topic: str, subtopics: List[Dict[str, Any]], difficulty: str = "medium") -> List[Dict[str, Any]]:
        """Generate quiz questions using Gemini AI."""

        subtopics_text = ""
        for i, subtopic in enumerate(subtopics[:4], 1):
            subtopics_text += f"{i}. {subtopic.get('title', '')}: {subtopic.get('explanation', '')}\n"

        prompt = f"""
        Create 4-5 multiple choice quiz questions for the topic: "{topic}"

        Based on these subtopics:
        {subtopics_text}

        Please provide a JSON response with this structure:
        {{
            "questions": [
                {{
                    "question": "Clear, specific question text",
                    "options": ["A) Correct answer", "B) Plausible wrong answer", "C) Plausible wrong answer", "D) Plausible wrong answer"],
                    "correct": "A",
                    "difficulty": "Easy|Medium|Hard",
                    "subtopic": "Relevant subtopic name"
                }}
            ]
        }}

        Requirements:
        - Questions should test actual understanding, not just memorization
        - All options should be plausible for the topic
        - Vary difficulty: 1-2 Easy, 2-3 Medium, 0-1 Hard
        - Questions should be specific to {topic}, not generic
        - Cover different subtopics when possible

        Return only the JSON response, no additional text.
        """

        try:
            response = await asyncio.to_thread(self.model.generate_content, prompt)

            # Extract JSON from response
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:-3]
            elif response_text.startswith('```'):
                response_text = response_text[3:-3]

            quiz_data = json.loads(response_text)
            questions = quiz_data.get("questions", [])

            study_logger.log_agent_response("GeminiService", f"Generated {len(questions)} quiz questions for: {topic}", questions_found=len(questions))
            return questions

        except Exception as e:
            study_logger.log_agent_response("GeminiService", f"Error generating quiz for {topic}: {str(e)}")
            # Fallback to basic questions
            return self._create_fallback_questions(topic, subtopics)

    async def generate_study_activities(self, topic: str, subtopics: List[Dict[str, Any]] = None,
                                       total_time_minutes: int = 60, user_experience: bool = False) -> List[Dict[str, Any]]:
        """Generate comprehensive study activities for a topic using Gemini AI."""

        experience_level = "intermediate to advanced" if user_experience else "beginner to intermediate"
        subtopic_info = ""

        if subtopics:
            subtopic_info = "Subtopics to cover:\n"
            for subtopic in subtopics[:5]:  # Limit to first 5 subtopics
                subtopic_info += f"- {subtopic.get('title', '')}: {subtopic.get('explanation', '')}\n"

        prompt = f"""
        Create a comprehensive study plan with specific learning activities for the topic: "{topic}"

        Target audience: {experience_level} learners
        Available study time: {total_time_minutes} minutes total

        {subtopic_info}

        Please provide a JSON response with 8-12 study activities in this structure:
        [
          {{
            "title": "Activity title",
            "type": "learning/practice/review",
            "focus": "Main focus area",
            "time_minutes": 15,
            "objective": "What the learner will accomplish",
            "description": "Detailed description of the activity"
          }}
        ]

        Requirements:
        - Mix of learning, practice, and review activities
        - Activities should be specific to {topic}, not generic
        - Time estimates should add up to approximately {total_time_minutes} minutes
        - Progressive difficulty from basic to advanced concepts
        - Include hands-on exercises and practical applications
        """

        try:
            response = await asyncio.to_thread(self.model.generate_content, prompt)
            response_text = response.text.strip()

            # Extract JSON from response
            start = response_text.find('[')
            end = response_text.rfind(']') + 1

            if start != -1 and end > start:
                json_str = response_text[start:end]
                activities = json.loads(json_str)

                # Validate and enhance activities
                validated_activities = []
                for activity in activities:
                    if isinstance(activity, dict) and activity.get('title'):
                        # Ensure required fields
                        validated_activity = {
                            "title": activity.get("title", "Study Activity"),
                            "type": activity.get("type", "learning"),
                            "focus": activity.get("focus", topic),
                            "time_minutes": activity.get("time_minutes", 15),
                            "objective": activity.get("objective", "Learn about " + topic),
                            "description": activity.get("description", "Study activity for " + topic)
                        }
                        validated_activities.append(validated_activity)

                study_logger.log_agent_response("GeminiService", f"Generated {len(validated_activities)} study activities for: {topic}")
                return validated_activities

            else:
                raise ValueError("Could not parse JSON response from Gemini")

        except Exception as e:
            study_logger.log_agent_response("GeminiService", f"Error generating study activities for {topic}: {str(e)}")

            # Return fallback activities
            return [
                {
                    "title": f"Introduction to {topic}",
                    "type": "learning",
                    "focus": "Foundation",
                    "time_minutes": 20,
                    "objective": f"Understand basic concepts of {topic}",
                    "description": f"Read and study fundamental concepts of {topic}"
                },
                {
                    "title": f"Practice {topic} Problems",
                    "type": "practice",
                    "focus": "Application",
                    "time_minutes": 25,
                    "objective": f"Apply {topic} knowledge through exercises",
                    "description": f"Work through practice problems related to {topic}"
                },
                {
                    "title": f"Review {topic} Key Points",
                    "type": "review",
                    "focus": "Reinforcement",
                    "time_minutes": 15,
                    "objective": f"Reinforce understanding of {topic}",
                    "description": f"Review and consolidate key concepts from {topic} studies"
                }
            ]

    async def generate_individual_activity(self, subtopic: Dict[str, Any], activity_type: str, topic: str) -> List[str]:
        """Generate specific study activities for a single subtopic using Gemini AI."""

        prompt = f"""
        Generate 3-4 specific, actionable {activity_type} activities for learning about:

        Topic: "{topic}"
        Subtopic: "{subtopic.get('title', '')}"
        Description: "{subtopic.get('explanation', '')}"
        Key Points: {subtopic.get('key_points', [])}

        Activity Type: {activity_type} (learning/practice/review)

        Requirements:
        - Activities should be specific and actionable
        - Tailored to the subject matter (not generic)
        - Appropriate for the activity type:
          * Learning: studying, reading, understanding concepts
          * Practice: hands-on exercises, applying knowledge
          * Review: reinforcing, connecting, testing recall
        - Each activity should be 1 clear sentence

        Return only a JSON array of strings:
        ["Activity 1", "Activity 2", "Activity 3", "Activity 4"]
        """

        try:
            response = await asyncio.to_thread(self.model.generate_content, prompt)

            # Extract JSON from response
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:-3]
            elif response_text.startswith('```'):
                response_text = response_text[3:-3]

            activities = json.loads(response_text)

            study_logger.log_agent_response("GeminiService", f"Generated {activity_type} activities for {subtopic.get('title', 'subtopic')}")
            return activities[:4] if isinstance(activities, list) else []

        except Exception as e:
            study_logger.log_agent_response("GeminiService", f"Error generating {activity_type} activities: {str(e)}")
            # Fallback to generic activities
            return self._create_fallback_activities(subtopic, activity_type)

    def _create_fallback_breakdown(self, topic: str, has_experience: bool) -> Dict[str, Any]:
        """Create fallback breakdown when API fails."""
        difficulty = "intermediate" if has_experience else "beginner"
        return {
            "intro": f"{topic.title()} is an important subject that encompasses various concepts and practical applications worth learning.",
            "subtopics": [
                {
                    "title": f"Introduction to {topic.title()}",
                    "explanation": f"Basic concepts and foundational knowledge of {topic}.",
                    "key_points": ["fundamental concepts", "basic principles", "key definitions", "importance", "applications"]
                },
                {
                    "title": f"Core Components",
                    "explanation": f"Main elements and essential parts that make up {topic}.",
                    "key_points": ["main components", "essential elements", "structure", "relationships", "functions"]
                },
                {
                    "title": f"Practical Applications",
                    "explanation": f"Real-world uses and practical implementations of {topic}.",
                    "key_points": ["use cases", "examples", "implementations", "best practices", "real applications"]
                },
                {
                    "title": f"Advanced Concepts",
                    "explanation": f"Complex ideas and advanced topics within {topic}.",
                    "key_points": ["advanced techniques", "complex concepts", "emerging trends", "expert knowledge", "future directions"]
                }
            ],
            "difficulty_level": difficulty,
            "estimated_study_time": 80
        }

    def _create_fallback_questions(self, topic: str, subtopics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create fallback questions when API fails."""
        questions = []

        for i, subtopic in enumerate(subtopics[:4]):
            key_points = subtopic.get('key_points', [])
            title = subtopic.get('title', f'Aspect {i+1} of {topic}')

            if key_points:
                questions.append({
                    "question": f"What is a key element of {title.lower()}?",
                    "options": [
                        f"A) {key_points[0]}",
                        "B) Unrelated concept",
                        "C) Different subject",
                        "D) Irrelevant topic"
                    ],
                    "correct": "A",
                    "difficulty": "Medium",
                    "subtopic": title
                })

        return questions

    def _create_fallback_activities(self, subtopic: Dict[str, Any], activity_type: str) -> List[str]:
        """Create fallback activities when API fails."""
        title = subtopic.get('title', 'Topic')

        if activity_type == "learning":
            return [
                f"Study {title} concepts and principles",
                f"Read about {title} fundamentals",
                f"Take notes on {title} key points",
                f"Understand {title} applications"
            ]
        elif activity_type == "practice":
            return [
                f"Apply {title} concepts to examples",
                f"Practice {title} techniques",
                f"Work through {title} exercises",
                f"Test {title} understanding"
            ]
        else:  # review
            return [
                f"Review {title} main concepts",
                f"Connect {title} to previous topics",
                f"Summarize {title} key points",
                f"Test recall of {title} knowledge"
            ]

# Global service instance
gemini_service = GeminiService()