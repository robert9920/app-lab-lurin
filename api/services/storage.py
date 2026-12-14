import os
from functools import lru_cache
from itertools import islice
from pathlib import PurePosixPath

from azure.core.exceptions import ResourceNotFoundError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings

from config import settings


@lru_cache
def container():
    url = os.environ["STORAGE_ACCOUNT_URL"]
    if not url.startswith("https://"):
        raise RuntimeError("Blob requiere HTTPS")
    return BlobServiceClient(url, credential=DefaultAzureCredential()).get_container_client(
        os.getenv("STORAGE_CONTAINER", "lab-reports")
    )


def local_path(key):
    if PurePosixPath(key).is_absolute() or ".." in PurePosixPath(key).parts:
        raise ValueError("Clave de archivo inválida")
    root = settings()["upload_dir"]
    path = (root / key).resolve()
    if root not in path.parents:
        raise ValueError("Ruta inválida")
    return path


def put(key, data, content_type="application/pdf"):
    if settings()["storage_mode"] == "azure":
        container().upload_blob(
            key, data, overwrite=False, content_settings=ContentSettings(content_type=content_type)
        )
    else:
        path = local_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as file:
            file.write(data)


def get(key):
    if settings()["storage_mode"] == "azure":
        return container().download_blob(key).readall()
    return local_path(key).read_bytes()


def delete(key):
    """Remove one stored file; a file that is already gone is not an error."""
    if settings()["storage_mode"] == "azure":
        try:
            container().delete_blob(key, delete_snapshots="include")
        except ResourceNotFoundError:
            pass
    else:
        local_path(key).unlink(missing_ok=True)


def delete_draft_photos(draft_id, limit=100):
    """Remove a bounded batch from the draft's declaration folder, including replaced photos."""
    prefix = f"fotos/solicitud/{draft_id}/"
    if settings()["storage_mode"] == "azure":
        client = container()
        names = list(
            islice(client.list_blob_names(name_starts_with=prefix, results_per_page=limit), limit + 1)
        )
        for name in names[:limit]:
            try:
                client.delete_blob(name, delete_snapshots="include")
            except ResourceNotFoundError:
                continue
        return len(names) <= limit
    folder = local_path(prefix)
    if not folder.exists():
        return True
    files = list(islice(folder.iterdir(), limit + 1))
    for file in files[:limit]:
        file.unlink(missing_ok=True)
    if len(files) <= limit:
        folder.rmdir()
        return True
    return False
