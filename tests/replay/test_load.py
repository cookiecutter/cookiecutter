"""test_load."""

import json
import os

import pytest

from cookiecutter import replay


@pytest.fixture
def template_name() -> str:
    """Fixture to return a valid template_name."""
    return 'cookiedozer_load'


@pytest.fixture
def replay_file(replay_test_dir, template_name):
    """Fixture to return a actual file name of the dump."""
    file_name = f'{template_name}.json'
    return os.path.join(replay_test_dir, file_name)


def test_value_error_if_key_missing_in_context(replay_test_dir) -> None:
    """Test that replay.load raises if the loaded context does not contain \
    'cookiecutter'."""
    with pytest.raises(ValueError):
        replay.load(replay_test_dir, 'invalid_replay')


@pytest.mark.parametrize('payload', ['null', '123', 'true', '["cookiecutter"]'])
def test_type_error_if_loaded_context_is_not_dict(tmp_path, payload) -> None:
    """Test that replay.load raises TypeError if the JSON root is not a dict."""
    (tmp_path / 'non_dict.json').write_text(payload, encoding='utf-8')
    with pytest.raises(TypeError, match='Context is required to be of type dict'):
        replay.load(tmp_path, 'non_dict')


def test_io_error_if_no_replay_file(replay_test_dir) -> None:
    """Test that replay.load raises if it cannot find a replay file."""
    with pytest.raises(IOError):
        replay.load(replay_test_dir, 'no_replay')


def test_run_json_load(
    mocker, mock_user_config, template_name, context, replay_test_dir, replay_file
) -> None:
    """Test that replay.load runs json.load under the hood and that the context \
    is correctly loaded from the file in replay_dir."""
    spy_get_replay_file = mocker.spy(replay, 'get_file_name')

    mock_json_load = mocker.patch('json.load', side_effect=json.load)

    loaded_context = replay.load(replay_test_dir, template_name)

    assert not mock_user_config.called
    spy_get_replay_file.assert_called_once_with(replay_test_dir, template_name)

    assert mock_json_load.call_count == 1
    (infile_handler,), _kwargs = mock_json_load.call_args
    assert infile_handler.name == replay_file
    assert loaded_context == context
