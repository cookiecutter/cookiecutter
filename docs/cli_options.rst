.. _command_line_options:

Command Line Options
--------------------

The ``cookiecutter`` command-line interface lets you generate projects from local or remote templates, override template variables, replay previous runs, and manage installed templates.

.. click:: cookiecutter.__main__:main
  :prog: cookiecutter

Examples
~~~~~~~~

Generate a project from a template repository or local directory:

.. code-block:: bash

    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage
    cookiecutter /path/to/local/template

Override template variables on the command line using ``EXTRA_CONTEXT`` (``key=value`` pairs) and skip prompts with ``--no-input``:

.. code-block:: bash

    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --no-input project_name="My Project" author_name="Jane Doe"

Check out a specific branch, tag, or commit, or select a template inside a subdirectory:

.. code-block:: bash

    cookiecutter https://github.com/user/repo.git --checkout develop
    cookiecutter https://github.com/user/repo.git --directory="directory1-name"

Specify the output directory and handle existing files:

.. code-block:: bash

    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --output-dir ./projects
    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --overwrite-if-exists
    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --skip-if-file-exists

Replay a previous generation or use a custom replay file:

.. code-block:: bash

    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --replay
    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --replay-file ./my-replay.json

Control hook execution and failure cleanup:

.. code-block:: bash

    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --accept-hooks no
    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --accept-hooks ask
    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --keep-project-on-failure

Use a custom configuration file or ignore user configuration:

.. code-block:: bash

    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --config-file ./cookiecutterrc
    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --default-config

List locally installed templates or inspect debug logs:

.. code-block:: bash

    cookiecutter --list-installed
    cookiecutter gh:audreyfeldroy/cookiecutter-pypackage --verbose --debug-file ./debug.log
    cookiecutter --version
