#!/usr/bin/env python3
"""
provenance.py —— Cross-Harness Note-to-Chat Provenance Standard for Obsidian Vaults.

Encapsulates reading, writing, and formatting of session provenance metadata
compatible across AGY IDE, Claude Code, Grok CLI, and OpenAI Codex.
"""

from pathlib import Path
from typing import Optional, Union

from note_adapter import ProvenanceMetadata, VaultNote

__all__ = ["ProvenanceMetadata", "ProvenanceManager"]


class ProvenanceManager:
    """
    Deprecated: Provenance operations are handled directly by VaultNote.
    This class is retained as a backward-compatibility shim.
    """

    @classmethod
    def attach_provenance(cls, file_path: Union[str, Path], meta: ProvenanceMetadata) -> bool:
        """Attaches provenance to a note file using VaultNote."""
        try:
            p = Path(file_path).resolve()
            if not p.is_file():
                return False
            note = VaultNote.load(p)
            return note.attach_provenance(meta)
        except Exception:
            return False

    @staticmethod
    def read_provenance(file_path: Union[str, Path]) -> Optional[ProvenanceMetadata]:
        """Reads provenance from a note file using VaultNote."""
        try:
            p = Path(file_path).resolve()
            if not p.is_file():
                return None
            return VaultNote.load(p).provenance
        except Exception:
            return None


