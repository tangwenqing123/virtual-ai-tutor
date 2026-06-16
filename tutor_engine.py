"""
Tutor Engine - Interactive Teaching Engine

Manages learning sessions with BKT knowledge tracing.
Now delegates to OrchestratorAgent.
"""
import asyncio
from typing import Any

from agents.base_agent import AgentContext
from agents.orchestrator_agent import OrchestratorAgent
from storage import save_session


class TutorEngine:
    """Interactive teaching engine with BKT knowledge tracing.

    Now delegates to OrchestratorAgent for core logic.
    """

    def __init__(self):
        self._orchestrator = OrchestratorAgent()
        # Keep sync wrappers for compatibility

    def _run_async(self, coro):
        """Run async coroutine in sync context."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is already running, create a new task
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, coro)
                    return future.result()
            else:
                return loop.run_until_complete(coro)
        except RuntimeError:
            # No event loop, create one
            return asyncio.run(coro)

    def start_session(self, topic: str, level: str = "beginner", user_id: str = "anonymous") -> dict:
        """Start a new learning session."""
        ctx = AgentContext(
            session_id="",
            request_type="start_session",
            input_data={"topic": topic, "level": level, "user_id": user_id},
        )

        result = self._run_async(self._orchestrator.process(ctx))
        r = result.agent_results.get("orchestrator", {})

        # Save to storage
        session_data = {
            "session_id": r.get("session_id"),
            "user_id": user_id,
            "topic": topic,
            "level": level,
            "syllabus": r.get("syllabus", ""),
            "concepts": r.get("concepts", []),
            "current_index": 0,
            "total_concepts": len(r.get("concepts", [])),
            "status": "in_progress",
            "mastery": r.get("mastery", {}),
        }
        save_session(session_data)

        # Return in original format
        return {
            "session_id": r.get("session_id"),
            "concepts": r.get("concepts", []),
            "mastery": r.get("mastery", {}),
            "syllabus": r.get("syllabus", ""),
            "user_id": user_id,
        }

    def teach(self, session_id: str) -> dict:
        """Generate teaching content for current concept."""
        ctx = AgentContext(
            session_id=session_id,
            request_type="teach",
            input_data={"session_id": session_id},
        )

        result = self._run_async(self._orchestrator.process(ctx))
        r = result.agent_results.get("orchestrator", {})

        if "error" in r:
            return r

        # Save session state (including teaching cache)
        session_data = {
            "session_id": session_id,
            "current_index": r.get("current_index", 0),
            "total_concepts": r.get("total_concepts", 0),
            "status": "in_progress",
            "mastery": r.get("all_mastery", r.get("mastery", {})),
            "teaching_cache": r.get("teaching_cache", {}),
        }
        save_session(session_data)

        # Return in original format
        return {
            "session_id": session_id,
            "concept_id": r.get("concept_id", ""),
            "concept_name": r.get("concept_name", ""),
            "explanation": r.get("explanation", ""),
            "question": r.get("question", ""),
            "choices": r.get("choices", []),
            "correct_answer": r.get("correct_answer", "A"),
            "hint": r.get("hint", ""),
            "mastery": r.get("mastery", 0.0),
            "current_index": r.get("current_index", 0),
            "total_concepts": r.get("total_concepts", 0)
        }

    def answer(self, session_id: str, concept_id: str, answer: str) -> dict:
        """Process answer and update mastery."""
        ctx = AgentContext(
            session_id=session_id,
            request_type="answer",
            input_data={
                "session_id": session_id,
                "concept_id": concept_id,
                "answer": answer
            },
        )

        result = self._run_async(self._orchestrator.process(ctx))
        r = result.agent_results.get("orchestrator", {})

        if "error" in r:
            return r

        # Save session state
        session_data = {
            "session_id": session_id,
            "current_index": r.get("current_index", 0),
            "total_concepts": r.get("total_concepts", 0),
            "status": "completed" if r.get("recommended_action") == "completed" else "in_progress",
            "mastery": r.get("all_mastery", {}),
        }
        save_session(session_data)

        # Return in original format (with next_concept for compatibility)
        return {
            "session_id": session_id,
            "concept_id": concept_id,
            "correct": r.get("correct", False),
            "correct_answer": r.get("correct_answer", ""),
            "feedback": r.get("feedback", ""),
            "mastery": r.get("mastery", 0.0),
            "is_mastered": r.get("is_mastered", False),
            "recommended_action": r.get("recommended_action", "continue"),
            "next_concept": r.get("next_concept"),
            "current_index": r.get("current_index", 0),
            "total_concepts": r.get("total_concepts", 0)
        }

    def resume_session(self, session_data: dict) -> dict:
        """Resume a session from saved data."""
        ctx = AgentContext(
            session_id=session_data.get("session_id", ""),
            request_type="restore_session",
            input_data={"session_data": session_data},
        )

        result = self._run_async(self._orchestrator.process(ctx))
        r = result.agent_results.get("orchestrator", {})

        if "error" in r:
            return r

        # Return in original format
        return {
            "session_id": r.get("session_id", ""),
            "concepts": r.get("concepts", []),
            "mastery": r.get("mastery", {}),
            "current_index": r.get("current_index", 0),
            "total_concepts": r.get("total_concepts", 0),
            "status": r.get("status", "in_progress"),
        }

    def get_state(self, session_id: str) -> dict:
        """Get full session state."""
        ctx = AgentContext(
            session_id=session_id,
            request_type="get_state",
            input_data={"session_id": session_id},
        )

        result = self._run_async(self._orchestrator.process(ctx))
        r = result.agent_results.get("orchestrator", {})

        if "error" in r:
            return r

        # Convert concepts format for compatibility
        concepts = r.get("concepts", [])

        return {
            "session_id": session_id,
            "topic": r.get("topic", ""),
            "level": r.get("level", ""),
            "status": r.get("status", ""),
            "current_index": r.get("current_index", 0),
            "total_concepts": r.get("total_concepts", 0),
            "concepts": concepts,
            "mastery": r.get("mastery", {})
        }


# Singleton instance
engine = TutorEngine()
