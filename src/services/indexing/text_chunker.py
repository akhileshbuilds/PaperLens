"""
File for Text Chunker. It defines the logic to split text into smaller chunks for indexing and searching.
"""

# Import external libraries
from dataclasses import dataclass

# Import internal modules
from src.schemas.indexing.models import ChunkMetadata, TextChunk
from src.settings.config import ChunkerSettings


@dataclass
class _Section:
    """
    Internal dataclass to represent a section of text with its name and content.
    """

    name: str | None
    text: str


class TextChunker:
    """
    Class for chunking large text into smaller chunks for indexing and searching.
    """

    def __init__(self, settings: ChunkerSettings) -> None:
        """
        Initialize the TextChunker with configuration settings.

        :param settings: ChunkerSettings object containing chunking configuration.
        """

        self.settings = settings

    def chunk_text(
        self,
        paper_id: str,
        text: str,
        title: str,
        year: int | None = None,
        citation_count: int | None = None,
        fields_of_study: list[str] | None = None,
        sections: list[_Section] | None = None,
    ) -> list[TextChunk]:
        """
        Chunk input text into smaller chunks based on configuration settings.

        :param paper_id: ID of the paper.
        :param text: The full text of the paper.
        :param title: Title of the paper.
        :param year: Publication year of the paper.
        :param citation_count: Number of citations for the paper.
        :param fields_of_study: List of fields of study for the paper.
        :param sections: List of sections to be chunked.

        :return: List of TextChunk objects representing the chunked text.
        """

        # If sections is None or empty, treat as a single section with the entire text
        if not sections:
            sections = [
                _Section(
                    name=None,
                    text=text,
                )
            ]

        # Merge small sections (less than chunk_min_size) into larger ones
        merged_sections = self._merge_small_sections(sections)

        # Initialize chunk index for unique chunk IDs
        chunk_index = 0

        # List to hold the final chunks
        final_chunks = []

        for section in merged_sections:
            # Split into smaller chunks based on chunk_size and chunk_overlap
            chunks = self._split_section(section.text)

            for i, chunk in enumerate(chunks):
                # Create a TextChunk object for each chunk
                text_chunk = TextChunk(
                    chunk_id=f"{paper_id}_chunk_{chunk_index}",
                    paper_id=paper_id,
                    text=chunk,
                    title=title,
                    year=year,
                    citation_count=citation_count,
                    fields_of_study=fields_of_study,
                    metadata=ChunkMetadata(
                        chunk_index=chunk_index,
                        section_name=section.name,
                        word_count=len(chunk.split()),
                        overlap_words=0 if i == 0 else self.settings.chunk_overlap,
                    ),
                )
                final_chunks.append(text_chunk)
                chunk_index += 1

        return final_chunks

    def _merge_small_sections(self, sections: list[_Section]) -> list[_Section]:
        """
        Merge small sections into larger ones based on chunk_min_size.

        :param sections: List of sections to be merged.
        :return: List of merged sections.
        """

        # Initialize list for merged sections and buffer for accumulating text and names
        merged_sections = []
        buffer = {
            "text": "",
            "name": "",
        }
        buffer_word_count = 0

        for section in sections:
            section_word_count = len(section.text.split())

            # If buffer is empty, initialize it with the current section
            if buffer_word_count == 0:
                buffer["text"] = section.text
                buffer["name"] = section.name or ""
                buffer_word_count = section_word_count
                continue

            # If buffer word count < min_chunk_size, append section's text to buffer, combine names
            if buffer_word_count < self.settings.chunk_min_size:
                buffer["text"] += " " + section.text
                buffer["name"] += f" | {section.name}" if buffer["name"] else section.name
                buffer_word_count += section_word_count
                        
            else:
                # If buffer word count >= min_chunk_size, save the buffer as a merged section, start fresh
                merged_sections.append(
                    _Section(
                        text=buffer["text"],
                        name=buffer["name"],
                    )
                )

                # Start fresh buffer with current section
                buffer = {
                    "text": section.text,
                    "name": section.name,
                }

                buffer_word_count = section_word_count

        # At the end, if buffer has leftover text → if ≥ min_chunk_size, emit as final section; otherwise append to the previous emitted section
        if buffer_word_count > 0:
            if buffer_word_count >= self.settings.chunk_min_size:
                merged_sections.append(
                    _Section(
                        text=buffer["text"],
                        name=buffer["name"],
                    )
                )
            else:
                # Append to the last emitted section if it exists
                if merged_sections:
                    last_section = merged_sections[-1]
                    last_section.text += " " + buffer["text"]
                    last_section.name = f"{last_section.name} | {buffer['name']}" if last_section.name else buffer["name"]

                else:
                    # If no previous section exists, emit the buffer as a new section
                    merged_sections.append(
                        _Section(
                            text=buffer["text"],
                            name=buffer["name"],
                        )
                    )

        return merged_sections

    def _split_section(
        self,
        section_text: str,
    ) -> list[str]:
        """
        Split section into smaller chunks based on chunk_size and chunk_overlap.

        :param section_text: The text of the section to be split.

        :return: List of strings representing the split chunks.
        """

        # Count words in the section
        words = section_text.split()
        num_words = len(words)

        if num_words <= self.settings.chunk_max_size:
            # No splitting needed, return as a single chunk
            return [section_text]

        else:
            # Split into smaller chunks using sliding window
            sub_chunks = self._sliding_window_chunking(words)

            return [" ".join(sub_chunk) for sub_chunk in sub_chunks]

    def _sliding_window_chunking(self, words: list[str]) -> list[list[str]]:
        """
        Perform sliding window chunking on large sections to create overlapping chunks.

        :param words: List of words in the section.
        :return: List of sub-chunks, each represented as a list of words.
        """

        chunk_size = self.settings.chunk_size
        overlap = self.settings.chunk_overlap

        sub_chunks = []
        step = chunk_size - overlap  # Step size for sliding window

        for i in range(0, len(words), step):
            # Create sub-chunk with chunk_size words
            sub_chunk = words[i : i + chunk_size]
            sub_chunks.append(sub_chunk)

        return sub_chunks
