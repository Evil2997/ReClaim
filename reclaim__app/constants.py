MEDIA_MIME_PREFIXES = ("image/", "video/")

DOC_MIME_PREFIXES = (
    "application/pdf",
    "application/json",
    "text/xml",
    "text/plain",
)

REQUIRED_CMDS = (
    "ddrescue",
    "fdisk",
    "lsblk",
    "file",
    "mount",
    "umount",
)

OPTIONAL_CMDS = (
    "photorec",
    "zip",
)

PROFILE_MEDIA_ONLY = "MEDIA_ONLY"
PROFILE_MEDIA_DOCS = "MEDIA_DOCS"

DEFAULT_UMASK = 0o077

# Layout names
DIR_IMAGE = "image"
DIR_MOUNT = "mount"
DIR_EXTRACTED = "extracted"
DIR_READY = "READY"
DIR_TRY_REPAIR = "TRY_REPAIR"
DIR_PHOTOREC = "photorec"
DIR_REPORT = "report"
DIR_TMP = "tmp"

REPORT_MD = "REPORT.md"
DDRESCUE_LOG = "ddrescue.log"
RAW_IMAGE_NAME = "disk.img"

# Extraction knobs (MVP)
COPY_MAX_BYTES_DEFAULT = 0  # 0 => no limit