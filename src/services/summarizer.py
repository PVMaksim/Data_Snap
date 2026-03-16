"""
Text summarization service using LLM APIs.
Generates summaries in different modes using Groq (primary) or Anthropic (fallback).
"""
import logging
from typing import Optional

from groq import Groq
from anthropic import Anthropic

from src.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class SummarizationError(Exception):
    """Custom exception for summarization errors."""
    pass


# ==============================================================================
# Prompts for different summary modes
# ==============================================================================

SHORT_SUMMARY_PROMPT = """
You are an expert at summarizing content. Create a concise summary of the following transcript.

Requirements:
- Write exactly 3-5 sentences
- Capture the main points and key message
- Write in the same language as the transcript
- Be clear and concise

Transcript:
{transcript}

Summary (in Russian):
"""

DETAILED_SUMMARY_PROMPT = """
You are an expert at analyzing and summarizing content. Create a detailed summary of the following transcript.

Requirements:
- Provide a brief overview (2-3 sentences)
- List key points as bullet points with explanations
- Include important details and context
- Write in Russian

Transcript:
{transcript}

Detailed Summary (in Russian):
"""

KEY_POINTS_PROMPT = """
You are an expert at extracting key insights from content. Extract the main ideas from the following transcript.

Requirements:
- List 5-10 key points
- Each point should be 1-2 sentences
- Focus on the most important ideas
- Write in Russian

Transcript:
{transcript}

Key Points (in Russian):
"""


def get_prompt_for_mode(mode: str, transcript: str) -> str:
    """
    Get the appropriate prompt for the summary mode.

    Args:
        mode: Summary mode (short, detailed, key_points)
        transcript: The transcript text to summarize

    Returns:
        Formatted prompt string
    """
    prompts = {
        "short": SHORT_SUMMARY_PROMPT,
        "detailed": DETAILED_SUMMARY_PROMPT,
        "key_points": KEY_POINTS_PROMPT,
    }

    prompt_template = prompts.get(mode, SHORT_SUMMARY_PROMPT)
    return prompt_template.format(transcript=transcript)


# ==============================================================================
# Groq API (primary)
# ==============================================================================

def summarize_with_groq(
    transcript: str,
    mode: str = "short",
    model: str = "mixtral-8x7b-32768",
) -> str:
    """
    Summarize text using Groq API.

    Args:
        transcript: The transcript text to summarize
        mode: Summary mode (short, detailed, key_points)
        model: Groq model to use (default: mixtral-8x7b-32768)

    Returns:
        Generated summary

    Raises:
        SummarizationError: If summarization fails
    """
    if not settings.groq_api_key:
        raise SummarizationError("Groq API key is not configured")

    client = Groq(api_key=settings.groq_api_key)
    prompt = get_prompt_for_mode(mode, transcript)

    logger.info(f"Summarizing with Groq (mode: {mode}, model: {model})")

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that summarizes content in Russian.",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.3,
            max_tokens=2000,
        )

        summary = response.choices[0].message.content.strip()
        logger.info(f"Groq summarization completed. Length: {len(summary)} chars")
        return summary

    except Exception as e:
        error_msg = f"Groq API error: {str(e)}"
        logger.error(error_msg)
        raise SummarizationError(error_msg)


# ==============================================================================
# Anthropic API (fallback)
# ==============================================================================

def summarize_with_anthropic(
    transcript: str,
    mode: str = "short",
    model: str = "claude-3-haiku-20240307",
) -> str:
    """
    Summarize text using Anthropic API (fallback).

    Args:
        transcript: The transcript text to summarize
        mode: Summary mode (short, detailed, key_points)
        model: Anthropic model to use (default: claude-3-haiku)

    Returns:
        Generated summary

    Raises:
        SummarizationError: If summarization fails
    """
    if not settings.anthropic_api_key:
        raise SummarizationError("Anthropic API key is not configured")

    client = Anthropic(api_key=settings.anthropic_api_key)
    prompt = get_prompt_for_mode(mode, transcript)

    logger.info(f"Summarizing with Anthropic (mode: {mode}, model: {model})")

    try:
        response = client.messages.create(
            model=model,
            max_tokens=2000,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        summary = response.content[0].text.strip()
        logger.info(f"Anthropic summarization completed. Length: {len(summary)} chars")
        return summary

    except Exception as e:
        error_msg = f"Anthropic API error: {str(e)}"
        logger.error(error_msg)
        raise SummarizationError(error_msg)


# ==============================================================================
# Main summarization function with fallback
# ==============================================================================

def summarize_text(
    transcript: str,
    mode: str = "short",
    use_fallback: bool = True,
) -> str:
    """
    Summarize text using Groq API with optional Anthropic fallback.

    Args:
        transcript: The transcript text to summarize
        mode: Summary mode (short, detailed, key_points)
        use_fallback: Whether to try Anthropic if Groq fails

    Returns:
        Generated summary

    Raises:
        SummarizationError: If summarization fails
    """
    # Validate mode
    valid_modes = ["short", "detailed", "key_points"]
    if mode not in valid_modes:
        raise SummarizationError(f"Invalid mode: {mode}. Must be one of {valid_modes}")

    # Validate transcript
    if not transcript or len(transcript.strip()) == 0:
        raise SummarizationError("Empty transcript provided")

    # Check transcript length and chunk if necessary
    # Groq max context is ~32K tokens, roughly 100K characters
    max_chars = 90000  # Safe limit
    if len(transcript) > max_chars:
        logger.info(f"Transcript too long ({len(transcript)} chars), chunking...")
        return summarize_chunked(transcript, mode, use_fallback)

    # Try Groq first
    try:
        return summarize_with_groq(transcript, mode)
    except SummarizationError as e:
        logger.warning(f"Groq failed: {e}")

        if use_fallback and settings.has_anthropic_fallback:
            logger.info("Trying Anthropic fallback...")
            try:
                return summarize_with_anthropic(transcript, mode)
            except SummarizationError as e2:
                logger.error(f"Anthropic also failed: {e2}")
                raise SummarizationError(f"Both APIs failed. Last error: {e2}")
        else:
            raise


def summarize_chunked(
    transcript: str,
    mode: str,
    use_fallback: bool,
    chunk_size: int = 80000,
) -> str:
    """
    Summarize long text by chunking and combining results.

    Args:
        transcript: Long transcript text
        mode: Summary mode
        use_fallback: Whether to try fallback
        chunk_size: Characters per chunk

    Returns:
        Combined summary
    """
    chunks = [
        transcript[i : i + chunk_size]
        for i in range(0, len(transcript), chunk_size)
    ]

    logger.info(f"Processing {len(chunks)} chunks")

    chunk_summaries = []
    for i, chunk in enumerate(chunks):
        logger.info(f"Processing chunk {i + 1}/{len(chunks)}")
        summary = summarize_text(chunk, mode="short", use_fallback=use_fallback)
        chunk_summaries.append(summary)

    # Combine chunk summaries into final summary
    combined = "\n\n".join(chunk_summaries)

    # If we have multiple chunks, do one final summarization
    if len(chunk_summaries) > 1:
        logger.info("Creating final combined summary...")
        final_prompt = f"""
Combine these partial summaries into one coherent summary:

{"=".join(chunk_summaries)}

Final Summary (in Russian):
"""
        try:
            final_summary = summarize_with_groq(final_prompt, mode)
            return final_summary
        except SummarizationError:
            # Return combined chunk summaries if final summarization fails
            return combined

    return combined
