import os
import re
from typing import Optional
from fastapi import HTTPException, UploadFile

CHUNK_SIZE_BYTES = 65536  # 64 KB bounded chunks
MAX_PDF_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_JD_FILE_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_AUDIO_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB (Groq Whisper limit)

PDF_HEADER_RE = re.compile(rb"^%PDF-\d\.\d")
SUPPORTED_JD_EXTENSIONS = {".pdf", ".txt", ".md"}

SUPPORTED_AUDIO_MIME_MAP = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".webm": "audio/webm",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
}


async def read_bounded_upload(file: UploadFile, max_bytes: int) -> bytes:
    """
    Read an UploadFile in bounded 64 KB chunks, rejecting oversized files before
    accumulating additional content. Permitted files (<= max_bytes) are buffered
    in memory after validation. Always closes the upload stream.
    """
    chunks: list[bytes] = []
    total = 0
    try:
        while True:
            chunk = await file.read(CHUNK_SIZE_BYTES)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                limit_mb = max_bytes // (1024 * 1024)
                raise HTTPException(
                    status_code=413,
                    detail=f"File too large. Max size is {limit_mb}MB.",
                )
            chunks.append(chunk)
    finally:
        await file.close()

    content = b"".join(chunks)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    return content


def validate_pdf_bytes(content: bytes, filename: Optional[str] = None) -> None:
    """
    Validate PDF extension (if filename provided), %PDF-x.y header, and %%EOF
    trailer presence to reject non-PDF or truncated files before parsing.
    """
    if filename is not None and not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    stripped = content.lstrip()
    if not PDF_HEADER_RE.match(stripped[:16]):
        raise HTTPException(status_code=400, detail="Invalid PDF file signature.")

    if b"%%EOF" not in content[-2048:]:
        raise HTTPException(
            status_code=400,
            detail="Malformed or truncated PDF file.",
        )


def _matches_audio_signature(ext: str, content: bytes) -> bool:
    if ext == ".wav":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WAVE"
    if ext == ".mp3":
        if content[:3] == b"ID3":
            return True
        if len(content) >= 3 and content[0] == 0xFF and (content[1] & 0xE6) == 0xE2:
            # MPEG-1/2 Layer III frame sync; reject invalid bitrate (0xF) and sample rate (0x3)
            bitrate_idx = (content[2] & 0xF0) >> 4
            sample_idx = (content[2] & 0x0C) >> 2
            return bitrate_idx not in (0x0, 0xF) and sample_idx != 0x3
        return False
    if ext in {".m4a", ".mp4"}:
        return len(content) >= 12 and content[4:8] == b"ftyp"
    if ext == ".webm":
        return len(content) >= 4 and content[:4] == b"\x1a\x45\xdf\xa3"
    if ext == ".ogg":
        return len(content) >= 4 and content[:4] == b"OggS"
    if ext == ".flac":
        return len(content) >= 4 and content[:4] == b"fLaC"
    return False


def validate_audio_upload(content: bytes, filename: Optional[str]) -> str:
    """
    Validate audio file extension against the supported allowlist and verify
    the binary signature matches the declared format. Returns provider MIME type.
    """
    if not filename:
        raise HTTPException(status_code=400, detail="Audio filename is required.")

    _, ext = os.path.splitext(filename.lower())
    if ext not in SUPPORTED_AUDIO_MIME_MAP:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format. Supported: wav, mp3, m4a, mp4, webm, ogg, flac.",
        )

    if not _matches_audio_signature(ext, content):
        raise HTTPException(
            status_code=400,
            detail="Audio file content does not match the declared file extension.",
        )

    return SUPPORTED_AUDIO_MIME_MAP[ext]


def validate_jd_filename(filename: Optional[str]) -> str:
    """
    Normalize and validate job-description filename before reading upload bytes.
    Allows only .pdf, .txt, and .md extensions.
    """
    if not filename or not filename.strip():
        raise HTTPException(
            status_code=400,
            detail="Job description filename is required.",
        )

    cleaned = filename.strip().replace("\\", "/")
    if cleaned.endswith("/"):
        raise HTTPException(
            status_code=400,
            detail="Invalid job description filename.",
        )

    basename = os.path.basename(cleaned)
    if not basename or basename in {".", ".."}:
        raise HTTPException(
            status_code=400,
            detail="Invalid job description filename.",
        )

    _, ext = os.path.splitext(basename.lower())
    if ext not in SUPPORTED_JD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported job description file format. Allowed: .pdf, .txt, .md.",
        )
    return ext


def validate_jd_file(
    content: bytes, ext: str, filename: Optional[str] = None
) -> tuple[str, str]:
    """
    Validate job-description content according to its validated extension.
    Returns ("pdf", "") for PDFs or ("text", decoded_utf8) for .txt/.md.
    """
    if ext == ".pdf":
        validate_pdf_bytes(content, filename)
        return ("pdf", "")

    try:
        return ("text", content.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400,
            detail="Job description file must be valid UTF-8 text.",
        ) from exc
