# study plan creation functionality

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from utils.simple_logger import study_logger
from tools.study_tools import study_tools
from services.gemini_service import gemini_service


class StudyPlanAgent:

    def __init__(self):
        self.name = "StudyPlanAgent"
        self.instruction = ("Create a personalized study plan with activities and schedules "
                           "based on the provided topic and user preferences. "
                           "Include daily activities, milestones, and time estimates.")

        study_logger.log_agent_initialization(self.name, self.instruction)
        self.tools = {
            "save_learning_note": study_tools.save_learning_note,
            "calculate_study_time": study_tools.calculate_study_time,
            "retrieve_learning_history": study_tools.retrieve_learning_history,
            "get_user_preferences": study_tools.get_user_preferences
        }

    async def create_study_plan(self, topic: str, subtopics: Optional[List[Dict[str, Any]]] = None,
                               quiz_result: Optional[Dict[str, Any]] = None,
                               user_id: str = "default_user", context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a personalized study plan using Gemini AI.

        Args:
            topic (str): Main topic for the study plan
            subtopics (List[Dict], optional): Subtopic details from TopicBreakdownAgent
            quiz_result (Dict, optional): Results from QuizGeneratorAgent to inform plan
            user_id (str): User identifier
            context (dict, optional): Additional context from session

        Returns:
            Dict containing study plan with activities and schedule
        """
        try:
            # Get user preferences and history
            user_prefs = study_tools.get_user_preferences(user_id)
            history = study_tools.retrieve_learning_history(user_id, topic)
            has_experience = history.get("total_sessions", 0) > 0

            # Calculate recommended study time
            study_time_result = study_tools.calculate_study_time(
                num_questions=quiz_result.get("total_questions", 5) if quiz_result else 5,
                difficulty_level=self._get_difficulty_from_context(quiz_result, subtopics),
                user_preferences=user_prefs
            )

            # Generate study activities using Gemini AI
            activities = await gemini_service.generate_study_activities(
                topic=topic,
                subtopics=subtopics or [],
                total_time_minutes=study_time_result.get("total_study_time_minutes", 60),
                user_experience=has_experience
            )

            # Create structured study plan
            study_plan = self._create_structured_plan(
                topic=topic,
                activities=activities,
                study_time_result=study_time_result,
                user_prefs=user_prefs,
                has_experience=has_experience
            )

            # Add milestones and progress tracking
            study_plan = self._add_milestones_and_tracking(study_plan, subtopics)

            # Save study plan as learning notes
            plan_summary = self._create_plan_summary(study_plan)
            study_tools.save_learning_note(
                topic=f"{topic} - Study Plan",
                note_text=plan_summary,
                user_id=user_id
            )

            result = {
                "agent": self.name,
                "topic": topic,
                "study_plan": study_plan,
                "total_activities": len(study_plan.get("daily_activities", [])),
                "estimated_completion_days": study_plan.get("estimated_days", 0),
                "total_study_time_minutes": study_time_result.get("total_study_time_minutes", 0),
                "has_previous_experience": has_experience,
                "personalized_for_user": user_id,
                "based_on_quiz": quiz_result is not None,
                "success": True
            }

            # Log the response with analysis
            response_text = self._format_response(result)
            study_logger.log_agent_response(
                agent_name=self.name,
                response=response_text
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
                response=f"Error creating study plan: {str(e)}"
            )

            return error_result

    def _get_difficulty_from_context(self, quiz_result: Optional[Dict], subtopics: Optional[List[Dict]]) -> str:
        """Determine difficulty level from available context."""
        if quiz_result and quiz_result.get("difficulty_distribution"):
            dist = quiz_result["difficulty_distribution"]
            if dist.get("Hard", 0) > dist.get("Easy", 0) + dist.get("Medium", 0):
                return "hard"
            elif dist.get("Easy", 0) > dist.get("Medium", 0) + dist.get("Hard", 0):
                return "easy"
            else:
                return "medium"
        elif subtopics:
            # Estimate difficulty based on number and complexity of subtopics
            if len(subtopics) > 8:
                return "hard"
            elif len(subtopics) < 4:
                return "easy"
            else:
                return "medium"
        else:
            return "medium"

    def _create_structured_plan(self, topic: str, activities: List[Dict[str, Any]],
                               study_time_result: Dict, user_prefs: Dict, has_experience: bool) -> Dict[str, Any]:
        """Create a structured study plan with daily activities and schedule."""
        # Calculate daily study time
        daily_study_minutes = user_prefs.get("daily_study_time_minutes", 60)
        total_time = study_time_result.get("total_study_time_minutes", 60)
        estimated_days = max(1, (total_time + daily_study_minutes - 1) // daily_study_minutes)

        # Organize activities by day
        daily_activities = self._organize_activities_by_day(activities, estimated_days, daily_study_minutes)

        # Create plan structure
        plan = {
            "topic": topic,
            "estimated_days": estimated_days,
            "daily_study_time_minutes": daily_study_minutes,
            "total_study_time_minutes": total_time,
            "difficulty_level": self._get_plan_difficulty(activities),
            "personalized": True,
            "based_on_experience": has_experience,
            "daily_activities": daily_activities,
            "learning_objectives": self._extract_learning_objectives(activities),
            "prerequisites": self._determine_prerequisites(topic, has_experience)
        }

        return plan

    def _organize_activities_by_day(self, activities: List[Dict], estimated_days: int, daily_minutes: int) -> List[Dict]:
        """Organize activities into daily schedules."""
        if not activities:
            return []

        daily_activities = []
        activities_per_day = max(1, len(activities) // estimated_days)

        for day in range(estimated_days):
            start_idx = day * activities_per_day
            end_idx = start_idx + activities_per_day if day < estimated_days - 1 else len(activities)
            day_activities = activities[start_idx:end_idx]

            daily_activities.append({
                "day": day + 1,
                "date": (datetime.now() + timedelta(days=day)).strftime("%Y-%m-%d"),
                "activities": day_activities,
                "estimated_time_minutes": min(daily_minutes, sum(a.get("time_minutes", 15) for a in day_activities)),
                "focus_areas": [a.get("focus", "General") for a in day_activities[:3]]  # Top 3 focus areas
            })

        return daily_activities

    def _add_milestones_and_tracking(self, plan: Dict, subtopics: Optional[List[Dict]]) -> Dict:
        """Add milestones and progress tracking to the plan."""
        milestones = []
        total_days = plan.get("estimated_days", 1)

        # Create milestone markers
        milestone_days = []
        if total_days > 1:
            milestone_days.append(total_days // 3)  # 33% mark
            milestone_days.append(2 * total_days // 3)  # 66% mark
            milestone_days.append(total_days)  # 100% mark

        for i, day in enumerate(milestone_days):
            milestone = {
                "day": day,
                "percentage": ((i + 1) * 100) // len(milestone_days),
                "description": f"Complete {(i + 1) * 100 // len(milestone_days)}% of study plan",
                "assessment": "Review progress and adjust if needed"
            }
            milestones.append(milestone)

        plan["milestones"] = milestones

        # Add progress tracking
        plan["progress_tracking"] = {
            "completed_days": 0,
            "total_days": total_days,
            "completed_activities": 0,
            "total_activities": len(plan.get("daily_activities", [])),
            "next_milestone": milestones[0] if milestones else None
        }

        return plan

    def _extract_learning_objectives(self, activities: List[Dict]) -> List[str]:
        """Extract learning objectives from activities."""
        objectives = []
        for activity in activities[:5]:  # Take first 5 activities for objectives
            objective = activity.get("objective", activity.get("title", "Study activity"))
            if objective and objective not in objectives:
                objectives.append(objective)
        return objectives

    def _determine_prerequisites(self, topic: str, has_experience: bool) -> List[str]:
        """Determine prerequisites based on topic and experience."""
        if has_experience:
            return ["Review previous notes", "Assess current knowledge level"]
        else:
            return ["Basic understanding recommended", "Prepare study materials", "Set up learning environment"]

    def _get_plan_difficulty(self, activities: List[Dict]) -> str:
        """Determine overall difficulty of the study plan."""
        if len(activities) > 10:
            return "Advanced"
        elif len(activities) > 5:
            return "Intermediate"
        else:
            return "Beginner"

    def _create_plan_summary(self, plan: Dict) -> str:
        """Create a summary of the study plan."""
        summary_parts = [
            f"Topic: {plan.get('topic', 'Unknown')}",
            f"Duration: {plan.get('estimated_days', 0)} days",
            f"Daily Time: {plan.get('daily_study_time_minutes', 0)} minutes"
        ]

        activities = plan.get('daily_activities', [])
        if activities:
            summary_parts.append(f"Activities: {len(activities)} daily sessions planned")

        return " | ".join(summary_parts)

    def _format_response(self, result: Dict[str, Any]) -> str:
        """Format the response for logging and display."""
        if not result.get("success"):
            return f"Error: {result.get('error', 'Unknown error')}"

        plan = result.get("study_plan", {})
        response_lines = [f"STUDY PLAN CREATED: {result['topic']}"]
        response_lines.append(f"Duration: {plan.get('estimated_days', 0)} days")
        response_lines.append(f"Total Time: {result.get('total_study_time_minutes', 0)} minutes")
        response_lines.append(f"Daily Activities: {result.get('total_activities', 0)}")
        response_lines.append(f"Difficulty: {plan.get('difficulty_level', 'Unknown')}")

        if plan.get("learning_objectives"):
            response_lines.append("\nLEARNING OBJECTIVES:")
            for obj in plan["learning_objectives"]:
                response_lines.append(f"• {obj}")

        daily_activities = plan.get("daily_activities", [])
        if daily_activities:
            response_lines.append("\nDAILY SCHEDULE:")
            for day_plan in daily_activities[:3]:  # Show first 3 days
                response_lines.append(f"Day {day_plan.get('day', 0)}: {day_plan.get('estimated_time_minutes', 0)} minutes")
                for activity in day_plan.get("activities", [])[:2]:  # Show first 2 activities per day
                    response_lines.append(f"  • {activity.get('title', 'Study activity')}")

        return "\n".join(response_lines)


# Global agent instance
study_plan_agent = StudyPlanAgent()