.. _symlinks:

Symlinks in Templates
---------------------

Cookiecutter **dereferences** (follows) symbolic links by default rather than preserving them as symlinks in the generated project. Understanding how Cookiecutter handles file and directory symlinks helps avoid unexpected results when designing or using templates.

How Cookiecutter Handles Symlinks
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

File symlinks
^^^^^^^^^^^^^

When Cookiecutter encounters a symlink to a file inside a template:

* **Rendered files**: Cookiecutter reads the contents of the target file, renders any Jinja2 expressions (unless the file is detected as binary), and writes a **regular file** at the corresponding location in the generated project.
* **Files in ``_copy_without_render``**: Cookiecutter copies the target file's contents and permissions as a **regular file** without rendering.

Directory symlinks
^^^^^^^^^^^^^^^^^^

Because Cookiecutter traverses template directories with ``os.walk()`` using its default ``followlinks=False`` behavior:

* **Standard (rendered) directories**: Cookiecutter does **not** descend into symlinked directories. Instead, it creates an **empty regular directory** in the generated project at that path.
* **Directories in ``_copy_without_render``**: Cookiecutter copies the directory using ``shutil.copytree()`` (with ``symlinks=False``), which dereferences the directory symlink and copies the target directory's contents as a **regular directory**.

.. warning::

    Broken symlinks (symlinks whose target does not exist) will cause an error when Cookiecutter attempts to read or copy them.

Sharing Files Across Multi-Template Repositories
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Dereferencing file symlinks is useful when organizing multiple templates in a single repository using :ref:`directories`. You can place shared files (such as ``LICENSE``, ``.gitignore``, or common configuration files) in a shared location and symlink them into each template directory. When a user generates a project from one of the templates, Cookiecutter resolves the symlinks and writes regular files into the output project.

Creating Symlinks in Generated Projects
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you want the **generated project** itself to contain actual symlinks, use a ``post_gen_project`` hook (see :doc:`hooks`).

Using a Python hook (``hooks/post_gen_project.py``) provides cross-platform support:

.. code-block:: python

    import os

    os.symlink("target_file.txt", "link_name.txt")

.. note::

    On Windows, creating symlinks with ``os.symlink()`` may require Administrator privileges or Developer Mode to be enabled.

Alternatively, for POSIX-only templates, you can use a shell hook (``hooks/post_gen_project.sh``):

.. code-block:: bash

    #!/bin/sh
    ln -s target_file.txt link_name.txt
