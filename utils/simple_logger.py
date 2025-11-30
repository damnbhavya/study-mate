# logging utilities
import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
from dataclasses import dataclass


@dataclass
class EvaluationMetrics:
    total_subtopics: int = 0
    total_questions_generated: int = 0
    total_memory_operations: int = 0
    memory_operations_success: int = 0
    response_quality_score: float = 0.0

    def calculate_completion_score(self) -> float:
        """Calculate overall completion score out of 100."""
        subtopic_score = min(self.total_subtopics / 4 * 25, 25) if self.total_subtopics else 0
        question_score = min(self.total_questions_generated / 5 * 25, 25) if self.total_questions_generated else 0
        memory_score = (self.memory_operations_success / max(self.total_memory_operations, 1)) * 25
        quality_score = self.response_quality_score * 25
        return subtopic_score + question_score + memory_score + quality_score


class StudyMateLogger:
    """Simple logger that can be completely silenced."""

    def __init__(self, name: str = "StudyMate", quiet_mode: bool = False, silent_mode: bool = False):
        self.silent_mode = silent_mode
        self.quiet_mode = quiet_mode
        self.metrics = EvaluationMetrics()
        self.session_start_time = datetime.now()

        # Only create logging if not silent
        if not silent_mode:
            self.logger = logging.getLogger(name)
            self.logger.setLevel(logging.INFO)
            self.logger.handlers.clear()

            # Create file logger - use single log file for production
            log_dir = Path("logs")
            log_dir.mkdir(exist_ok=True)
            file_handler = logging.FileHandler(
                log_dir / "studymate.log",
                encoding='utf-8'
            )
            file_formatter = logging.Formatter(
                '%(asctime)s | %(levelname)s | %(message)s'
            )
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
        else:
            self.logger = None

    def log_agent_initialization(self, agent_name: str, instruction: str) -> None:
        """Log agent initialization."""
        if self.silent_mode:
            return
        if self.logger:
            self.logger.info(f"🤖 AGENT INITIALIZED: {agent_name}")

    def log_tool_call(self, tool_name: str, parameters: Dict[str, Any], result: Any) -> None:
        """Log tool calls."""
        # Always track metrics regardless of silent mode
        if tool_name == "save_learning_note":
            self.metrics.total_memory_operations += 1
            if result and "success" in str(result).lower():
                self.metrics.memory_operations_success += 1
        elif tool_name == "retrieve_learning_history":
            self.metrics.total_memory_operations += 1
            if result and len(str(result)) > 10:
                self.metrics.memory_operations_success += 1

        if self.silent_mode:
            return
        if self.logger:
            self.logger.info(f"🔧 TOOL CALL: {tool_name}")

    def log_memory_operation(self, operation: str, key: str, success: bool, data_size: int = 0) -> None:
        """Log memory operations."""
        # Always track metrics regardless of silent mode
        self.metrics.total_memory_operations += 1
        if success:
            self.metrics.memory_operations_success += 1

        if self.silent_mode:
            return
        if self.logger:
            status = "SUCCESS" if success else "FAILED"
            self.logger.info(f"💾 MEMORY {operation.upper()}: {key} - {status}")

    def log_session_transition(self, session_id: str, action: str) -> None:
        """Log session transitions."""
        if self.silent_mode:
            return
        if self.logger:
            self.logger.info(f"🔄 SESSION {action.upper()}: {session_id}")

    def log_agent_response(self, agent_name: str, response: str, subtopics_found: int = 0, questions_found: int = 0) -> None:
        """Log agent responses."""
        # Always track metrics regardless of silent mode
        if subtopics_found > 0:
            self.metrics.total_subtopics = subtopics_found
        if questions_found > 0:
            self.metrics.total_questions_generated = questions_found

        # Calculate response quality score
        quality_indicators = [
            len(response) > 50,  # Substantial content
            response.count('\n') > 1,  # Multi-line format
            any(keyword in response.lower() for keyword in ['study', 'learn', 'topic', 'question']),  # Relevant content
            response.count('\n') > 2,  # Structured format
            any(marker in response for marker in ['1.', '2.', 'A)', 'B)', '-', '*'])  # Lists or structure
        ]
        self.metrics.response_quality_score = sum(quality_indicators) / len(quality_indicators)

        if self.silent_mode:
            return
        if self.logger:
            self.logger.info(f"AGENT RESPONSE ({agent_name}): {response[:100]}...")

    def log_evaluation_results(self) -> None:
        """Log evaluation results."""
        if self.silent_mode:
            return
        if self.logger:
            completion_score = self.metrics.calculate_completion_score()
            self.logger.info(f"📊 FINAL EVALUATION: {completion_score:.1f}/100")

    def display_agent_content(self, agent_name: str, content: str) -> None:
        """Display agent content to user."""
        # Ensure content is safe for Windows terminal by encoding/decoding
        try:
            safe_content = content.encode('ascii', errors='replace').decode('ascii')
        except Exception:
            # Fallback: remove any non-ASCII characters
            safe_content = ''.join(char if ord(char) < 128 else '?' for char in content)

        if self.silent_mode:
            # In silent mode, show only the content without any formatting
            print(safe_content)
        elif not self.quiet_mode:
            print(f"\n{agent_name}:")
            print("-" * 50)
            print(safe_content)
            print("-" * 50)

    def reset_metrics(self) -> None:
        """Reset metrics."""
        self.metrics = EvaluationMetrics()
        self.session_start_time = datetime.now()


# Global logger instance
study_logger = StudyMateLogger(quiet_mode=True)

def set_logger_mode(quiet: bool = False, silent: bool = False):
    """Set logger mode."""
    global study_logger
    study_logger.silent_mode = silent
    study_logger.quiet_mode = quiet
    if silent:
        study_logger.logger = None  # Completely disable logging