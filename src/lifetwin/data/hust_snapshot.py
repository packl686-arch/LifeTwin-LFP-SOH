from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path, PurePosixPath
import struct
from zipfile import BadZipFile, ZipFile, ZipInfo


HUST_CAMPAIGN_ID = "HUST_DEEP_TRANSFER_2022"
HUST_SOURCE_FAMILY_ID = "HUST_LFP_DISCHARGE_PROTOCOLS"
HUST_ZENODO_RECORD_ID = "19688272"
HUST_ZENODO_ARCHIVE_BYTES = 1_393_245_274
HUST_ZENODO_ARCHIVE_MD5 = "de6b6d1b0b20616fbb96c72f3231c082"
HUST_MENDELEY_DATASET_DOI = "10.17632/nsc7hnsg4s.2"
HUST_MENDELEY_FILE_UUID = "5ca0ac3e-d598-4d07-8dcb-879aa047e98b"
HUST_MENDELEY_ARCHIVE_BYTES = 1_188_136_932
HUST_MENDELEY_ETAG = "afc87e37124d177194937933390a6666-57"
HUST_MENDELEY_S3_VERSION_ID = "xCDZo3gX5fYcgXjabHagBMU4XtBj90ad"
HUST_MENDELEY_ARCHIVE_MD5 = "96d8b45936ae29b6bb94b79dea987f36"
HUST_MENDELEY_ARCHIVE_SHA256 = (
    "071d24617153693b0d29059568525e620f6af6512acc9d00c98c7adcf15125db"
)
HUST_EXPECTED_PHYSICAL_IDS = tuple(
    f"{group}-{cell}"
    for group in range(1, 11)
    for cell in range(1, 9)
    if (group, cell) not in {(2, 1), (5, 8), (6, 7)}
)


class HustSnapshotError(ValueError):
    """Raised when the frozen HUST wrapper snapshot is incomplete or ambiguous."""


@dataclass(frozen=True)
class ZipMetadataEntry:
    filename: str
    compressed_size: int
    uncompressed_size: int
    crc32: str
    compression_method: int
    flag_bits: int
    is_directory: bool


@dataclass(frozen=True)
class HustArchiveInventory:
    campaign_id: str
    source_family_id: str
    archive_entry_count: int
    directory_entry_count: int
    pkl_entry_count: int
    physical_cell_count: int
    physical_cell_ids: tuple[str, ...]
    directory_entries: tuple[str, ...]
    total_compressed_entry_bytes: int
    total_uncompressed_entry_bytes: int
    semantic_content_read_count: int
    pickle_deserialization_count: int
    direct_prefix_capable: bool
    allowed_role: str


def _safe_archive_path(filename: str) -> PurePosixPath:
    if "\\" in filename:
        raise HustSnapshotError("Archive paths must use POSIX separators")
    path = PurePosixPath(filename)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise HustSnapshotError(f"Unsafe archive entry path: {filename!r}")
    return path


def _validate_entries(entries: tuple[ZipMetadataEntry, ...]) -> HustArchiveInventory:
    if len(entries) != 78:
        raise HustSnapshotError(
            f"Frozen HUST archive must contain 78 entries, found {len(entries)}"
        )
    names = [entry.filename for entry in entries]
    if len(names) != len(set(names)):
        raise HustSnapshotError("HUST archive contains duplicate entry paths")
    for entry in entries:
        _safe_archive_path(entry.filename)
        if entry.flag_bits & 0x1:
            raise HustSnapshotError("Encrypted HUST entries are not permitted")

    directories = tuple(sorted(entry.filename for entry in entries if entry.is_directory))
    files = tuple(entry for entry in entries if not entry.is_directory)
    if len(directories) != 1 or len(files) != 77:
        raise HustSnapshotError(
            "Frozen HUST archive must contain one directory and 77 files"
        )
    if any(PurePosixPath(entry.filename).suffix.casefold() != ".pkl" for entry in files):
        raise HustSnapshotError("Every non-directory HUST entry must be a pkl")
    if any(entry.uncompressed_size <= 0 for entry in files):
        raise HustSnapshotError("HUST pkl entries must be non-empty")

    basenames = [PurePosixPath(entry.filename).name for entry in files]
    if len(basenames) != len(set(basenames)):
        raise HustSnapshotError("HUST physical-cell basenames are duplicated")
    prefix = "HUST_"
    physical_ids = tuple(
        sorted(
            PurePosixPath(name).stem[len(prefix) :]
            for name in basenames
            if PurePosixPath(name).stem.startswith(prefix)
        )
    )
    if len(physical_ids) != len(files) or set(physical_ids) != set(
        HUST_EXPECTED_PHYSICAL_IDS
    ):
        raise HustSnapshotError(
            "HUST processed filenames do not match the frozen 77-cell identity set"
        )

    return HustArchiveInventory(
        campaign_id=HUST_CAMPAIGN_ID,
        source_family_id=HUST_SOURCE_FAMILY_ID,
        archive_entry_count=len(entries),
        directory_entry_count=len(directories),
        pkl_entry_count=len(files),
        physical_cell_count=len(physical_ids),
        physical_cell_ids=physical_ids,
        directory_entries=directories,
        total_compressed_entry_bytes=sum(entry.compressed_size for entry in files),
        total_uncompressed_entry_bytes=sum(entry.uncompressed_size for entry in files),
        semantic_content_read_count=0,
        pickle_deserialization_count=0,
        direct_prefix_capable=False,
        allowed_role="development_candidate_only_full_pickle_not_direct_prefix",
    )


def _validate_mendeley_original_entries(
    entries: tuple[ZipMetadataEntry, ...],
) -> HustArchiveInventory:
    if len(entries) != 78:
        raise HustSnapshotError(
            "Frozen HUST Mendeley archive must contain 78 entries, "
            f"found {len(entries)}"
        )
    names = [entry.filename for entry in entries]
    if len(names) != len(set(names)):
        raise HustSnapshotError("HUST Mendeley archive contains duplicate entry paths")
    for entry in entries:
        _safe_archive_path(entry.filename)
        if entry.flag_bits & 0x1:
            raise HustSnapshotError("Encrypted HUST Mendeley entries are not permitted")

    directories = tuple(sorted(entry.filename for entry in entries if entry.is_directory))
    files = tuple(entry for entry in entries if not entry.is_directory)
    if directories != ("our_data/",) or len(files) != 77:
        raise HustSnapshotError(
            "Frozen HUST Mendeley archive must contain our_data/ and 77 files"
        )
    if any(
        PurePosixPath(entry.filename).parent != PurePosixPath("our_data")
        or PurePosixPath(entry.filename).suffix.casefold() != ".pkl"
        for entry in files
    ):
        raise HustSnapshotError(
            "Every HUST Mendeley file must be a direct our_data/*.pkl member"
        )
    if any(entry.uncompressed_size <= 0 for entry in files):
        raise HustSnapshotError("HUST Mendeley pkl entries must be non-empty")

    basenames = [PurePosixPath(entry.filename).name for entry in files]
    if len(basenames) != len(set(basenames)):
        raise HustSnapshotError("HUST Mendeley physical-cell basenames are duplicated")
    physical_ids = tuple(sorted(PurePosixPath(name).stem for name in basenames))
    if set(physical_ids) != set(HUST_EXPECTED_PHYSICAL_IDS):
        raise HustSnapshotError(
            "HUST Mendeley filenames do not match the frozen 77-cell identity set"
        )

    return HustArchiveInventory(
        campaign_id=HUST_CAMPAIGN_ID,
        source_family_id=HUST_SOURCE_FAMILY_ID,
        archive_entry_count=len(entries),
        directory_entry_count=len(directories),
        pkl_entry_count=len(files),
        physical_cell_count=len(physical_ids),
        physical_cell_ids=physical_ids,
        directory_entries=directories,
        total_compressed_entry_bytes=sum(entry.compressed_size for entry in files),
        total_uncompressed_entry_bytes=sum(entry.uncompressed_size for entry in files),
        semantic_content_read_count=0,
        pickle_deserialization_count=0,
        direct_prefix_capable=False,
        allowed_role=(
            "development_candidate_only_original_full_pickle_requires_guardian"
        ),
    )


def _from_zip_info(info: ZipInfo) -> ZipMetadataEntry:
    return ZipMetadataEntry(
        filename=info.filename,
        compressed_size=int(info.compress_size),
        uncompressed_size=int(info.file_size),
        crc32=f"{info.CRC:08x}",
        compression_method=int(info.compress_type),
        flag_bits=int(info.flag_bits),
        is_directory=info.is_dir(),
    )


def audit_hust_archive_inventory(archive_path: str | Path) -> HustArchiveInventory:
    """Read the ZIP central directory only; never open or deserialize a pkl entry."""

    path = Path(archive_path)
    if not path.is_file():
        raise HustSnapshotError(f"HUST archive is missing: {path}")
    try:
        with ZipFile(path) as archive:
            entries = tuple(_from_zip_info(info) for info in archive.infolist())
    except (BadZipFile, OSError) as exc:
        raise HustSnapshotError("HUST archive central directory is unreadable") from exc
    return _validate_entries(entries)


def audit_hust_mendeley_original_archive_inventory(
    archive_path: str | Path,
) -> HustArchiveInventory:
    """Read only the original deposit's ZIP directory; never open a pkl member."""

    path = Path(archive_path)
    if not path.is_file():
        raise HustSnapshotError(f"HUST Mendeley archive is missing: {path}")
    try:
        with ZipFile(path) as archive:
            entries = tuple(_from_zip_info(info) for info in archive.infolist())
    except (BadZipFile, OSError) as exc:
        raise HustSnapshotError(
            "HUST Mendeley archive central directory is unreadable"
        ) from exc
    return _validate_mendeley_original_entries(entries)


def parse_zip_central_directory_tail(
    tail_bytes: bytes,
    *,
    total_archive_bytes: int,
) -> tuple[ZipMetadataEntry, ...]:
    """Parse a classic single-disk ZIP central directory contained in an EOF tail."""

    if total_archive_bytes < len(tail_bytes) or len(tail_bytes) < 22:
        raise HustSnapshotError("ZIP tail length is inconsistent with the remote object")
    eocd_offset = tail_bytes.rfind(b"PK\x05\x06")
    if eocd_offset < 0 or eocd_offset + 22 > len(tail_bytes):
        raise HustSnapshotError("ZIP end-of-central-directory record is absent")
    (
        signature,
        disk_number,
        central_disk,
        disk_entries,
        total_entries,
        central_size,
        central_offset,
        comment_length,
    ) = struct.unpack_from("<4s4H2IH", tail_bytes, eocd_offset)
    if signature != b"PK\x05\x06":
        raise HustSnapshotError("ZIP EOCD signature changed")
    if eocd_offset + 22 + comment_length != len(tail_bytes):
        raise HustSnapshotError("ZIP tail has trailing bytes or a truncated comment")
    if disk_number != 0 or central_disk != 0 or disk_entries != total_entries:
        raise HustSnapshotError("Multi-disk ZIP snapshots are not supported")
    if total_entries == 0xFFFF or central_size == 0xFFFFFFFF:
        raise HustSnapshotError("ZIP64 snapshots require a separate frozen parser")

    tail_start = total_archive_bytes - len(tail_bytes)
    cursor = central_offset - tail_start
    central_end = cursor + central_size
    if cursor < 0 or central_end > eocd_offset:
        raise HustSnapshotError("ZIP central directory is not fully contained in the tail")

    entries: list[ZipMetadataEntry] = []
    header_format = "<4s6H3I5H2I"
    header_size = struct.calcsize(header_format)
    for _ in range(total_entries):
        if cursor + header_size > central_end:
            raise HustSnapshotError("ZIP central directory entry is truncated")
        values = struct.unpack_from(header_format, tail_bytes, cursor)
        if values[0] != b"PK\x01\x02":
            raise HustSnapshotError("ZIP central directory signature changed")
        flag_bits = int(values[3])
        compression_method = int(values[4])
        crc32 = int(values[7])
        compressed_size = int(values[8])
        uncompressed_size = int(values[9])
        name_length = int(values[10])
        extra_length = int(values[11])
        entry_comment_length = int(values[12])
        record_end = (
            cursor
            + header_size
            + name_length
            + extra_length
            + entry_comment_length
        )
        if record_end > central_end:
            raise HustSnapshotError("ZIP central directory variable fields are truncated")
        name_bytes = tail_bytes[cursor + header_size : cursor + header_size + name_length]
        encoding = "utf-8" if flag_bits & 0x800 else "cp437"
        try:
            filename = name_bytes.decode(encoding)
        except UnicodeDecodeError as exc:
            raise HustSnapshotError("ZIP entry filename encoding is invalid") from exc
        entries.append(
            ZipMetadataEntry(
                filename=filename,
                compressed_size=compressed_size,
                uncompressed_size=uncompressed_size,
                crc32=f"{crc32:08x}",
                compression_method=compression_method,
                flag_bits=flag_bits,
                is_directory=filename.endswith("/"),
            )
        )
        cursor = record_end
    if cursor != central_end:
        raise HustSnapshotError("ZIP central directory byte count is inconsistent")
    return tuple(entries)


def audit_hust_remote_tail(
    tail_path: str | Path,
    *,
    total_archive_bytes: int = HUST_ZENODO_ARCHIVE_BYTES,
) -> HustArchiveInventory:
    path = Path(tail_path)
    if not path.is_file():
        raise HustSnapshotError(f"HUST remote tail is missing: {path}")
    return _validate_entries(
        parse_zip_central_directory_tail(
            path.read_bytes(), total_archive_bytes=total_archive_bytes
        )
    )


def audit_hust_mendeley_original_remote_tail(
    tail_path: str | Path,
    *,
    total_archive_bytes: int = HUST_MENDELEY_ARCHIVE_BYTES,
) -> HustArchiveInventory:
    path = Path(tail_path)
    if not path.is_file():
        raise HustSnapshotError(f"HUST Mendeley remote tail is missing: {path}")
    return _validate_mendeley_original_entries(
        parse_zip_central_directory_tail(
            path.read_bytes(), total_archive_bytes=total_archive_bytes
        )
    )


def _archive_hashes(path: Path) -> tuple[str, str]:
    md5 = hashlib.md5(usedforsecurity=False)
    sha256 = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            md5.update(chunk)
            sha256.update(chunk)
    return md5.hexdigest(), sha256.hexdigest()


def audit_hust_mendeley_original_transport(
    archive_path: str | Path,
) -> dict[str, object]:
    """Hash and inventory the exact public object without opening any pkl member."""

    path = Path(archive_path)
    if not path.is_file():
        raise HustSnapshotError(f"HUST Mendeley archive is missing: {path}")
    size_bytes = int(path.stat().st_size)
    if size_bytes != HUST_MENDELEY_ARCHIVE_BYTES:
        raise HustSnapshotError(
            "HUST Mendeley archive byte count differs from the frozen object: "
            f"{size_bytes} != {HUST_MENDELEY_ARCHIVE_BYTES}"
        )
    md5, sha256 = _archive_hashes(path)
    if md5 != HUST_MENDELEY_ARCHIVE_MD5:
        raise HustSnapshotError("HUST Mendeley archive MD5 changed")
    if sha256 != HUST_MENDELEY_ARCHIVE_SHA256:
        raise HustSnapshotError("HUST Mendeley archive SHA-256 changed")
    inventory = audit_hust_mendeley_original_archive_inventory(path)
    return {
        "schema_version": "lifetwin.hust_mendeley_transport_audit.v0.1",
        "snapshot_id": f"MENDELEY_V2_HUST_SHA256_{sha256.upper()}",
        "dataset_doi": HUST_MENDELEY_DATASET_DOI,
        "file_uuid": HUST_MENDELEY_FILE_UUID,
        "archive_filename": path.name,
        "archive_size_bytes": size_bytes,
        "archive_md5": md5,
        "archive_sha256": sha256,
        "transport_identity": {
            "etag": HUST_MENDELEY_ETAG,
            "s3_version_id": HUST_MENDELEY_S3_VERSION_ID,
        },
        "inventory": asdict(inventory),
        "assertions": {
            "archive_hash_complete": True,
            "central_directory_only": True,
            "pkl_entry_open_count": 0,
            "pickle_deserialization_count": 0,
            "individual_outcome_accessed": False,
            "training_authorized": False,
            "confirmation_eligible": False,
        },
    }


def audit_frozen_hust_zenodo_snapshot(archive_path: str | Path) -> dict[str, object]:
    """Verify exact object identity and central metadata without reading pkl content."""

    path = Path(archive_path)
    if not path.is_file():
        raise HustSnapshotError(f"HUST archive is missing: {path}")
    size_bytes = int(path.stat().st_size)
    if size_bytes != HUST_ZENODO_ARCHIVE_BYTES:
        raise HustSnapshotError(
            "HUST archive byte count differs from the frozen Zenodo object: "
            f"{size_bytes} != {HUST_ZENODO_ARCHIVE_BYTES}"
        )
    md5, sha256 = _archive_hashes(path)
    if md5 != HUST_ZENODO_ARCHIVE_MD5:
        raise HustSnapshotError("HUST archive MD5 differs from the Zenodo record")
    inventory = audit_hust_archive_inventory(path)
    return {
        "schema_version": "lifetwin.hust_snapshot_audit.v0.1",
        "snapshot_id": (
            "ZENODO_19688272_HUST_MD5_"
            f"{HUST_ZENODO_ARCHIVE_MD5.upper()}"
        ),
        "zenodo_record_id": HUST_ZENODO_RECORD_ID,
        "archive_filename": path.name,
        "archive_size_bytes": size_bytes,
        "archive_md5": md5,
        "archive_sha256": sha256,
        "inventory": asdict(inventory),
        "assertions": {
            "archive_hash_complete": True,
            "central_directory_only": True,
            "pkl_entry_open_count": 0,
            "pickle_deserialization_count": 0,
            "individual_outcome_accessed": False,
            "training_authorized": False,
            "confirmation_eligible": False,
        },
    }
