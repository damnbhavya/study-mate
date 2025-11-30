# memory management functionality

import json
import pickle
from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, asdict
from collections import defaultdict
import hashlib
from utils.simple_logger import study_logger


@dataclass
class MemoryEntry:
    key: str
    value: Any
    timestamp: datetime
    tags: List[str]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
            "tags": self.tags,
            "metadata": self.metadata
        }

    def matches_tags(self, target_tags: List[str]) -> bool:
        """Check if entry matches any of the target tags."""
        return any(tag in self.tags for tag in target_tags)


class InMemoryMemoryService:
    """In-memory memory service for long-term storage and retrieval."""

    def __init__(self):
        # Main memory storage: key -> MemoryEntry
        self.memory: Dict[str, MemoryEntry] = {}

        # Tag index for fast tag-based searches: tag -> [keys]
        self.tag_index: Dict[str, List[str]] = defaultdict(list)

        # User-specific memory: user_id -> {category -> [keys]}
        self.user_memory: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))

        # Semantic similarity index (simple keyword-based)
        self.keyword_index: Dict[str, List[str]] = defaultdict(list)

    def save(self, key: str, value: Any, tags: Optional[List[str]] = None,
             metadata: Optional[Dict[str, Any]] = None, user_id: str = "default") -> bool:
        """
        Save a value to memory with optional tags and metadata.

        Args:
            key (str): Unique identifier for the value
            value (Any): Value to store
            tags (List[str], optional): Tags for categorization
            metadata (Dict[str, Any], optional): Additional metadata
            user_id (str): User identifier

        Returns:
            bool: True if successful
        """
        try:
            # Create memory entry
            entry = MemoryEntry(
                key=key,
                value=value,
                timestamp=datetime.now(),
                tags=tags or [],
                metadata=metadata or {}
            )

            # Store in main memory
            self.memory[key] = entry

            # Update tag index
            for tag in entry.tags:
                if key not in self.tag_index[tag]:
                    self.tag_index[tag].append(key)

            # Update user memory index
            category = metadata.get("category", "general") if metadata else "general"
            if key not in self.user_memory[user_id][category]:
                self.user_memory[user_id][category].append(key)

            # Update keyword index for simple semantic search
            self._update_keyword_index(key, str(value))

            study_logger.log_memory_operation(
                operation="SAVE",
                key=key,
                success=True,
                data_size=len(str(value))
            )

            return True

        except Exception as e:
            study_logger.log_memory_operation(
                operation="SAVE",
                key=key,
                success=False
            )
            study_logger.logger.error(f"Failed to save to memory: {e}")
            return False

    def retrieve(self, key: str) -> Optional[Any]:
        """
        Retrieve a value from memory by key.

        Args:
            key (str): Key to retrieve

        Returns:
            Any: Stored value or None if not found
        """
        try:
            entry = self.memory.get(key)

            if entry:
                study_logger.log_memory_operation(
                    operation="RETRIEVE",
                    key=key,
                    success=True,
                    data_size=len(str(entry.value))
                )
                return entry.value
            else:
                study_logger.log_memory_operation(
                    operation="RETRIEVE",
                    key=key,
                    success=False
                )
                return None

        except Exception as e:
            study_logger.log_memory_operation(
                operation="RETRIEVE",
                key=key,
                success=False
            )
            study_logger.logger.error(f"Failed to retrieve from memory: {e}")
            return None

    def search_by_tags(self, tags: List[str], user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search memory entries by tags.

        Args:
            tags (List[str]): Tags to search for
            user_id (str, optional): Filter by user ID

        Returns:
            List[Dict[str, Any]]: Matching memory entries
        """
        try:
            matching_keys = set()

            # Find keys matching any of the tags
            for tag in tags:
                matching_keys.update(self.tag_index.get(tag, []))

            # Filter by user if specified
            if user_id:
                user_keys = set()
                for category_keys in self.user_memory[user_id].values():
                    user_keys.update(category_keys)
                matching_keys &= user_keys

            # Retrieve matching entries
            results = []
            for key in matching_keys:
                entry = self.memory.get(key)
                if entry:
                    results.append(entry.to_dict())

            # Sort by timestamp (most recent first)
            results.sort(key=lambda x: x["timestamp"], reverse=True)

            study_logger.log_memory_operation(
                operation="SEARCH_TAGS",
                key=f"tags:{','.join(tags)}",
                success=True,
                data_size=len(results)
            )

            return results

        except Exception as e:
            study_logger.log_memory_operation(
                operation="SEARCH_TAGS",
                key=f"tags:{','.join(tags)}",
                success=False
            )
            study_logger.logger.error(f"Failed to search by tags: {e}")
            return []

    def search_by_keywords(self, keywords: List[str], user_id: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search memory entries by keywords (simple semantic search).

        Args:
            keywords (List[str]): Keywords to search for
            user_id (str, optional): Filter by user ID
            limit (int): Maximum number of results

        Returns:
            List[Dict[str, Any]]: Matching memory entries
        """
        try:
            # Simple keyword matching
            keyword_matches = defaultdict(int)

            for keyword in keywords:
                keyword_lower = keyword.lower()
                for indexed_keyword, keys in self.keyword_index.items():
                    if keyword_lower in indexed_keyword:
                        for key in keys:
                            keyword_matches[key] += 1

            # Filter by user if specified
            if user_id:
                user_keys = set()
                for category_keys in self.user_memory[user_id].values():
                    user_keys.update(category_keys)
                keyword_matches = {k: v for k, v in keyword_matches.items() if k in user_keys}

            # Sort by relevance (number of keyword matches)
            sorted_keys = sorted(keyword_matches.keys(), key=lambda k: keyword_matches[k], reverse=True)

            # Retrieve top results
            results = []
            for key in sorted_keys[:limit]:
                entry = self.memory.get(key)
                if entry:
                    result = entry.to_dict()
                    result["relevance_score"] = keyword_matches[key]
                    results.append(result)

            study_logger.log_memory_operation(
                operation="SEARCH_KEYWORDS",
                key=f"keywords:{','.join(keywords)}",
                success=True,
                data_size=len(results)
            )

            return results

        except Exception as e:
            study_logger.log_memory_operation(
                operation="SEARCH_KEYWORDS",
                key=f"keywords:{','.join(keywords)}",
                success=False
            )
            study_logger.logger.error(f"Failed to search by keywords: {e}")
            return []

    def get_user_memory(self, user_id: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all memory entries for a specific user.

        Args:
            user_id (str): User identifier
            category (str, optional): Filter by category

        Returns:
            List[Dict[str, Any]]: User's memory entries
        """
        try:
            results = []

            if category:
                # Get specific category
                keys = self.user_memory[user_id].get(category, [])
            else:
                # Get all categories
                keys = []
                for category_keys in self.user_memory[user_id].values():
                    keys.extend(category_keys)

            # Retrieve entries
            for key in keys:
                entry = self.memory.get(key)
                if entry:
                    results.append(entry.to_dict())

            # Sort by timestamp (most recent first)
            results.sort(key=lambda x: x["timestamp"], reverse=True)

            study_logger.log_memory_operation(
                operation="GET_USER_MEMORY",
                key=f"user:{user_id}",
                success=True,
                data_size=len(results)
            )

            return results

        except Exception as e:
            study_logger.log_memory_operation(
                operation="GET_USER_MEMORY",
                key=f"user:{user_id}",
                success=False
            )
            study_logger.logger.error(f"Failed to get user memory: {e}")
            return []

    def delete(self, key: str) -> bool:
        """
        Delete a memory entry.

        Args:
            key (str): Key to delete

        Returns:
            bool: True if successful
        """
        try:
            if key not in self.memory:
                return False

            entry = self.memory[key]

            # Remove from main memory
            del self.memory[key]

            # Remove from tag index
            for tag in entry.tags:
                if key in self.tag_index[tag]:
                    self.tag_index[tag].remove(key)
                    if not self.tag_index[tag]:
                        del self.tag_index[tag]

            # Remove from user memory index
            for user_categories in self.user_memory.values():
                for category_keys in user_categories.values():
                    if key in category_keys:
                        category_keys.remove(key)

            # Remove from keyword index
            self._remove_from_keyword_index(key)

            study_logger.log_memory_operation(
                operation="DELETE",
                key=key,
                success=True
            )

            return True

        except Exception as e:
            study_logger.log_memory_operation(
                operation="DELETE",
                key=key,
                success=False
            )
            study_logger.logger.error(f"Failed to delete from memory: {e}")
            return False

    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory usage statistics."""
        total_entries = len(self.memory)
        total_tags = len(self.tag_index)
        total_users = len(self.user_memory)

        # Calculate memory usage estimate
        memory_size_estimate = sum(len(str(entry.value)) for entry in self.memory.values())

        return {
            "total_entries": total_entries,
            "total_tags": total_tags,
            "total_users": total_users,
            "memory_size_estimate_bytes": memory_size_estimate,
            "average_entry_size": memory_size_estimate / max(total_entries, 1),
            "tags_distribution": {tag: len(keys) for tag, keys in self.tag_index.items()}
        }

    def _update_keyword_index(self, key: str, content: str) -> None:
        """Update keyword index for semantic search."""
        # Simple keyword extraction
        words = content.lower().split()
        unique_words = set(word.strip('.,!?;:"()[]{}') for word in words if len(word) > 2)

        for word in unique_words:
            if key not in self.keyword_index[word]:
                self.keyword_index[word].append(key)

    def _remove_from_keyword_index(self, key: str) -> None:
        """Remove key from keyword index."""
        keys_to_remove = []
        for keyword, keys in self.keyword_index.items():
            if key in keys:
                keys.remove(key)
                if not keys:
                    keys_to_remove.append(keyword)

        for keyword in keys_to_remove:
            del self.keyword_index[keyword]


# Global memory service instance
memory_service = InMemoryMemoryService()