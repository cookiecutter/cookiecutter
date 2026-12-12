"""Utility functions for handling and fetching repo archives in zip format."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import requests

from cookiecutter.exceptions import InvalidZipRepository
from cookiecutter.prompt import prompt_and_delete, read_repo_password
from cookiecutter.utils import make_sure_path_exists


def unzip(
    zip_uri: str,
    is_url: bool,
    clone_to_dir: Path | str = ".",
    no_input: bool = False,
    password: str | None = None,
) -> str:
    """Download and unpack a zipfile at a given URI.

    This will download the zipfile to the cookiecutter repository,
    and unpack into a temporary directory.

    :param zip_uri: The URI for the zipfile.
    :param is_url: Is the zip URI a URL or a file?
    :param clone_to_dir: The cookiecutter repository directory
        to put the archive into.
    :param no_input: Do not prompt for user input and eventually force a refresh of
        cached resources.
    :param password: The password to use when unpacking the repository.
    """
    # Ensure that clone_to_dir exists
    clone_to_dir = Path(clone_to_dir).expanduser()
    make_sure_path_exists(clone_to_dir)

    if is_url:
        # Build the name of the cached zipfile,
        # and prompt to delete if it already exists.
        from urllib.parse import urlparse

        identifier = os.path.basename(urlparse(zip_uri).path.rstrip('/')) or 'template.zip'
        zip_path = os.path.join(clone_to_dir, identifier)

        if os.path.exists(zip_path):
            download = prompt_and_delete(zip_path, no_input=no_input)
        else:
            download = True

        if download:
            # (Re) download the zipfile
            with requests.get(zip_uri, stream=True, timeout=100) as r:
                r.raise_for_status()
                with open(zip_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=1024):
                        if chunk:  # filter out keep-alive new chunks
                            f.write(chunk)
    else:
        # Just use the local zipfile as-is.
        zip_path = os.path.abspath(zip_uri)

    # Now unpack the repository. The zipfile will be unpacked
    # into a temporary directory
    try:
        # Use context manager so the file descriptor is always released, even if
        # an exception occurs while processing the archive. This prevents file
        # handle leaks on operating systems that keep the underlying ZIP file
        # locked until it is explicitly closed.
        with ZipFile(zip_path) as zip_file:
            if len(zip_file.namelist()) == 0:
                msg = f'Zip repository {zip_uri} is empty'
                raise InvalidZipRepository(msg)

            # The first record in the zipfile should be the directory entry for
            # the archive. If it isn't a directory, there's a problem.
            first_filename = zip_file.namelist()[0]
            if not first_filename.endswith('/'):
                msg = f"Zip repository {zip_uri} does not include a top-level directory"
                raise InvalidZipRepository(msg)

            # Construct the final target directory
            project_name = first_filename[:-1]
            unzip_base = tempfile.mkdtemp()
            unzip_base_resolved = Path(unzip_base).resolve()
            unzip_path_resolved = (unzip_base_resolved / project_name).resolve()
            if (
                os.path.isabs(project_name)
                or unzip_path_resolved == unzip_base_resolved
                or unzip_base_resolved not in unzip_path_resolved.parents
            ):
                msg = f"Zip repository {zip_uri} has an invalid top-level directory: {first_filename!r}"
                raise InvalidZipRepository(msg)
            unzip_path = str(unzip_path_resolved)

            # Extract the zip file into the temporary directory
            try:
                zip_file.extractall(path=unzip_base)
            except RuntimeError as runtime_err:
                # File is password protected; try to get a password from the
                # environment; if that doesn't work, ask the user.
                if password is not None:
                    try:
                        zip_file.extractall(
                            path=unzip_base, pwd=password.encode('utf-8')
                        )
                    except RuntimeError as e:
                        msg = 'Invalid password provided for protected repository'
                        raise InvalidZipRepository(msg) from e
                elif no_input:
                    msg = 'Unable to unlock password protected repository'
                    raise InvalidZipRepository(msg) from runtime_err
                else:
                    retry: int | None = 0
                    while retry is not None:
                        try:
                            password = read_repo_password('Repo password')
                            zip_file.extractall(
                                path=unzip_base, pwd=password.encode('utf-8')
                            )
                            retry = None
                        except RuntimeError as e:  # noqa: PERF203
                            retry += 1  # type: ignore[operator]
                            if retry == 3:
                                msg = (
                                    'Invalid password provided for protected repository'
                                )
                                raise InvalidZipRepository(msg) from e

    except BadZipFile as e:
        msg = f'Zip repository {zip_uri} is not a valid zip archive:'
        raise InvalidZipRepository(msg) from e

    return unzip_path
