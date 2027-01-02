"""Verify generate context behaviour and context overwrite priorities."""

from __future__ import annotations

import os
import re
from collections import OrderedDict
from collections.abc import Iterator
from typing import Any

import pytest

from cookiecutter import generate
from cookiecutter.exceptions import ContextDecodingException
from cookiecutter.prompt import YesNoPrompt


def context_data() -> Iterator[tuple[dict[str, Any], dict[str, Any]]]:
    """Generate pytest parametrization variables for test.

    Return ('input_params, expected_context') tuples.
    """
    context = (
        {'context_file': 'tests/test-generate-context/test.json'},
        {'test': {'1': 2, 'some_key': 'some_val'}},
    )

    context_with_default = (
        {
            'context_file': 'tests/test-generate-context/test.json',
            'default_context': {'1': 3},
        },
        {'test': {'1': 3, 'some_key': 'some_val'}},
    )

    context_with_extra = (
        {
            'context_file': 'tests/test-generate-context/test.json',
            'extra_context': {'1': 4},
        },
        {'test': {'1': 4, 'some_key': 'some_val'}},
    )

    context_with_default_and_extra = (
        {
            'context_file': 'tests/test-generate-context/test.json',
            'default_context': {'1': 3},
            'extra_context': {'1': 5},
        },
        {'test': {'1': 5, 'some_key': 'some_val'}},
    )

    yield context
    yield context_with_default
    yield context_with_extra
    yield context_with_default_and_extra


@pytest.mark.usefixtures('clean_system')
@pytest.mark.parametrize('input_params, expected_context', context_data())
def test_generate_context(input_params, expected_context) -> None:
    """Verify input contexts combinations result in expected content on output."""
    assert generate.generate_context(**input_params) == expected_context


@pytest.mark.usefixtures('clean_system')
def test_generate_context_with_json_decoding_error() -> None:
    """Verify malformed JSON file generates expected error output."""
    with pytest.raises(ContextDecodingException) as excinfo:
        generate.generate_context('tests/test-generate-context/invalid-syntax.json')
    # original message from json module should be included
    pattern = 'Expecting \'{0,1}:\'{0,1} delimiter: line 1 column (19|20) \\(char 19\\)'
    assert re.search(pattern, str(excinfo.value))
    # File name should be included too...for testing purposes, just test the
    # last part of the file. If we wanted to test the absolute path, we'd have
    # to do some additional work in the test which doesn't seem that needed at
    # this point.
    path = os.path.sep.join(['tests', 'test-generate-context', 'invalid-syntax.json'])
    assert path in str(excinfo.value)


def test_default_context_replacement_in_generate_context() -> None:
    """Verify default content settings are correctly replaced by template settings.

    Make sure that the default for list variables of `orientation` is based on
    the user config (`choices_template.json`) and not changed to a single value
    from `default_context`.
    """
    expected_context = {
        'choices_template': OrderedDict(
            [
                ('full_name', 'Raphael Pierzina'),
                ('github_username', 'hackebrot'),
                ('project_name', 'Kivy Project'),
                ('repo_name', '{{cookiecutter.project_name|lower}}'),
                ('orientation', ['landscape', 'all', 'portrait']),
            ]
        )
    }

    generated_context = generate.generate_context(
        context_file='tests/test-generate-context/choices_template.json',
        default_context={
            'not_in_template': 'foobar',
            'project_name': 'Kivy Project',
            'orientation': 'landscape',
        },
        extra_context={
            'also_not_in_template': 'foobar2',
            'github_username': 'hackebrot',
        },
    )

    assert generated_context == expected_context


def test_generate_context_decodes_non_ascii_chars() -> None:
    """Verify `generate_context` correctly decodes non-ascii chars."""
    expected_context = {
        'non_ascii': OrderedDict(
            [
                ('full_name', 'éèà'),
            ]
        )
    }

    generated_context = generate.generate_context(
        context_file='tests/test-generate-context/non_ascii.json'
    )

    assert generated_context == expected_context


@pytest.fixture
def template_context():
    """Fixture. Populates template content for future tests."""
    return OrderedDict(
        [
            ('full_name', 'Raphael Pierzina'),
            ('github_username', 'hackebrot'),
            ('project_name', 'Kivy Project'),
            ('repo_name', '{{cookiecutter.project_name|lower}}'),
            ('orientation', ['all', 'landscape', 'portrait']),
            ('deployment_regions', ['eu', 'us', 'ap']),
            (
                'deployments',
                {
                    'preprod': ['eu', 'us', 'ap'],
                    'prod': ['eu', 'us', 'ap'],
                },
            ),
        ]
    )


def test_apply_overwrites_does_include_unused_variables(template_context) -> None:
    """Verify `apply_overwrites_to_context` skips variables that are not in context."""
    generate.apply_overwrites_to_context(
        context=template_context, overwrite_context={'not in template': 'foobar'}
    )

    assert 'not in template' not in template_context


def test_apply_overwrites_sets_non_list_value(template_context) -> None:
    """Verify `apply_overwrites_to_context` work with string variables."""
    generate.apply_overwrites_to_context(
        context=template_context, overwrite_context={'repo_name': 'foobar'}
    )

    assert template_context['repo_name'] == 'foobar'


def test_apply_overwrites_does_not_modify_choices_for_invalid_overwrite() -> None:
    """Verify variables overwrite for list if variable not in list ignored."""
    expected_context = {
        'choices_template': OrderedDict(
            [
                ('full_name', 'Raphael Pierzina'),
                ('github_username', 'hackebrot'),
                ('project_name', 'Kivy Project'),
                ('repo_name', '{{cookiecutter.project_name|lower}}'),
                ('orientation', ['all', 'landscape', 'portrait']),
            ]
        )
    }

    with pytest.warns(UserWarning, match="Invalid default received"):
        generated_context = generate.generate_context(
            context_file='tests/test-generate-context/choices_template.json',
            default_context={
                'not_in_template': 'foobar',
                'project_name': 'Kivy Project',
                'orientation': 'foobar',
            },
            extra_context={
                'also_not_in_template': 'foobar2',
                'github_username': 'hackebrot',
            },
        )

    assert generated_context == expected_context


def test_apply_overwrites_invalid_overwrite(template_context) -> None:
    """Verify variables overwrite for list if variable not in list not ignored."""
    with pytest.raises(ValueError):
        generate.apply_overwrites_to_context(
            context=template_context, overwrite_context={'orientation': 'foobar'}
        )


def test_apply_overwrites_sets_multichoice_values(template_context) -> None:
    """Verify variable overwrite for list given multiple valid values."""
    generate.apply_overwrites_to_context(
        context=template_context,
        overwrite_context={'deployment_regions': ['eu']},
    )
    assert template_context['deployment_regions'] == ['eu']


def test_apply_overwrites_invalid_multichoice_values(template_context) -> None:
    """Verify variable overwrite for list given invalid list entries not ignored."""
    with pytest.raises(ValueError):
        generate.apply_overwrites_to_context(
            context=template_context,
            overwrite_context={'deployment_regions': ['na']},
        )


def test_apply_overwrites_error_additional_values(template_context) -> None:
    """Verify variable overwrite for list given additional entries not ignored."""
    with pytest.raises(ValueError):
        generate.apply_overwrites_to_context(
            context=template_context,
            overwrite_context={'deployment_regions': ['eu', 'na']},
        )


def test_apply_overwrites_in_dictionaries(template_context) -> None:
    """Verify variable overwrite for lists nested in dictionary variables."""
    generate.apply_overwrites_to_context(
        context=template_context,
        overwrite_context={'deployments': {'preprod': ['eu'], 'prod': ['ap']}},
    )
    assert template_context['deployments']['preprod'] == ['eu']
    assert template_context['deployments']['prod'] == ['ap']


def test_apply_overwrites_sets_default_for_choice_variable(template_context) -> None:
    """Verify overwritten list member became a default value."""
    generate.apply_overwrites_to_context(
        context=template_context, overwrite_context={'orientation': 'landscape'}
    )

    assert template_context['orientation'] == ['landscape', 'all', 'portrait']


def test_apply_overwrites_in_nested_dict() -> None:
    """Verify nested dict in default content settings are correctly replaced."""
    expected_context = {
        'nested_dict': OrderedDict(
            [
                ('full_name', 'Raphael Pierzina'),
                ('github_username', 'hackebrot'),
                (
                    'project',
                    OrderedDict(
                        [
                            ('name', 'My Kivy Project'),
                            ('description', 'My Kivy Project'),
                            ('repo_name', '{{cookiecutter.project_name|lower}}'),
                            ('orientation', ["all", "landscape", "portrait"]),
                        ]
                    ),
                ),
            ]
        )
    }

    generated_context = generate.generate_context(
        context_file='tests/test-generate-context/nested_dict.json',
        default_context={
            'not_in_template': 'foobar',
            'project': {
                'description': 'My Kivy Project',
            },
        },
        extra_context={
            'also_not_in_template': 'foobar2',
            'github_username': 'hackebrot',
            'project': {
                'name': 'My Kivy Project',
            },
        },
    )

    assert generated_context == expected_context


def test_apply_overwrite_context_as_in_nested_dict_with_additional_values() -> None:
    """Verify nested dict in default content settings are correctly added.

    The `apply_overwrites_to_context` function should add the extra values to the dict.
    """
    expected = OrderedDict({"key1": "value1", "key2": "value2"})
    context = OrderedDict({"key1": "value1"})
    overwrite_context = OrderedDict({"key2": "value2"})
    generate.apply_overwrites_to_context(
        context,
        overwrite_context,
        in_dictionary_variable=True,
    )
    assert context == expected


def test_apply_overwrites_in_nested_dict_additional_values() -> None:
    """Verify nested dict in default content settings are correctly added."""
    expected_context = {
        'nested_dict_additional': OrderedDict(
            [
                ('mainkey1', 'mainvalue1'),
                (
                    'mainkey2',
                    OrderedDict(
                        [
                            ('subkey1', 'subvalue1'),
                            (
                                'subkey2',
                                OrderedDict(
                                    [
                                        ('subsubkey1', 'subsubvalue1'),
                                        ('subsubkey2', 'subsubvalue2_default'),
                                        ('subsubkey3', 'subsubvalue3_extra'),
                                    ]
                                ),
                            ),
                            ('subkey4', 'subvalue4_default'),
                            ('subkey5', 'subvalue5_extra'),
                        ]
                    ),
                ),
            ]
        )
    }

    generated_context = generate.generate_context(
        context_file='tests/test-generate-context/nested_dict_additional.json',
        default_context={
            'not_in_template': 'foobar',
            'mainkey2': {
                'subkey2': {
                    'subsubkey2': 'subsubvalue2_default',
                },
                'subkey4': 'subvalue4_default',
            },
        },
        extra_context={
            'also_not_in_template': 'foobar2',
            'mainkey2': {
                'subkey2': {
                    'subsubkey3': 'subsubvalue3_extra',
                },
                'subkey5': 'subvalue5_extra',
            },
        },
    )

    assert generated_context == expected_context


@pytest.mark.parametrize(
    "overwrite_value, expected",
    [(bool_string, {'key': True}) for bool_string in YesNoPrompt.yes_choices]
    + [(bool_string, {'key': False}) for bool_string in YesNoPrompt.no_choices],
)
def test_apply_overwrites_overwrite_value_as_boolean_string(overwrite_value, expected):
    """Verify boolean conversion for valid overwrite values."""
    context = {'key': not expected['key']}
    overwrite_context = {'key': overwrite_value}
    generate.apply_overwrites_to_context(context, overwrite_context)
    assert context == expected


def test_apply_overwrites_error_overwrite_value_as_boolean_string():
    """Verify boolean conversion for invalid overwrite values."""
    context = {'key': True}
    overwrite_context = {'key': 'invalid'}
    with pytest.raises(ValueError):
        generate.apply_overwrites_to_context(context, overwrite_context)


@pytest.mark.parametrize(
    ('context', 'overwrite_context', 'error_fragment'),
    [
        (
            OrderedDict([('flag', True), ('after', 'before')]),
            OrderedDict([('flag', 'invalid'), ('after', 'updated')]),
            'flag could not be converted to a boolean',
        ),
        (
            OrderedDict([('choice', ['one', 'two']), ('after', 'before')]),
            OrderedDict([('choice', 'invalid'), ('after', 'updated')]),
            'invalid provided for choice variable choice',
        ),
        (
            OrderedDict([('multi', ['one', 'two']), ('after', 'before')]),
            OrderedDict([('multi', ['invalid']), ('after', 'updated')]),
            'provided for multi-choice variable multi',
        ),
    ],
)
def test_apply_overwrites_continues_after_invalid_overwrite(
    context, overwrite_context, error_fragment
):
    """Verify an invalid overwrite does not prevent later values being applied."""
    with pytest.raises(ValueError, match=error_fragment):
        generate.apply_overwrites_to_context(context, overwrite_context)

    assert context['after'] == 'updated'


def test_apply_overwrites_empty_context_is_noop() -> None:
    """Verify an empty overwrite mapping leaves the context unchanged."""
    context = OrderedDict([('value', 'original')])

    generate.apply_overwrites_to_context(context, OrderedDict())

    assert context == OrderedDict([('value', 'original')])


def test_apply_overwrites_all_invalid_values_are_reported() -> None:
    """Verify an all-invalid mapping reports every error without mutations."""
    context = OrderedDict(
        [
            ('flag', True),
            ('choice', ['one', 'two']),
            ('multi', ['one', 'two']),
        ]
    )
    overwrite_context = OrderedDict(
        [
            ('flag', 'bad-flag'),
            ('choice', 'bad-choice'),
            ('multi', ['bad-multi']),
        ]
    )

    with pytest.raises(ValueError) as excinfo:
        generate.apply_overwrites_to_context(context, overwrite_context)

    message = str(excinfo.value)
    assert 'bad-flag' in message
    assert 'bad-choice' in message
    assert 'bad-multi' in message
    assert context == OrderedDict(
        [
            ('flag', True),
            ('choice', ['one', 'two']),
            ('multi', ['one', 'two']),
        ]
    )


def test_apply_overwrites_valid_invalid_valid_order() -> None:
    """Verify valid entries before and after an invalid entry are applied."""
    context = OrderedDict(
        [('first', 'old'), ('flag', True), ('last', 'old')]
    )
    overwrite_context = OrderedDict(
        [
            ('first', 'new-first'),
            ('flag', 'bad-flag'),
            ('last', 'new-last'),
        ]
    )

    with pytest.raises(ValueError, match='bad-flag'):
        generate.apply_overwrites_to_context(context, overwrite_context)

    assert context == OrderedDict(
        [('first', 'new-first'), ('flag', True), ('last', 'new-last')]
    )


def test_apply_overwrites_does_not_collect_unrelated_value_error() -> None:
    """Verify unrelated ValueErrors from context values still propagate."""

    class ValueErrorList(list):
        def __contains__(self, value):
            msg = 'unrelated list failure'
            raise ValueError(msg)

    with pytest.raises(ValueError, match='unrelated list failure'):
        generate.apply_overwrites_to_context(
            {'choice': ValueErrorList(['one'])}, {'choice': 'one'}
        )


def test_apply_overwrites_reports_all_invalid_overwrites() -> None:
    """Verify all invalid overwrite messages are included in one error."""
    context = OrderedDict(
        [
            ('flag', True),
            ('choice', ['one', 'two']),
            ('multi', ['one', 'two']),
            ('after', 'before'),
        ]
    )
    overwrite_context = OrderedDict(
        [
            ('flag', 'invalid'),
            ('choice', 'invalid'),
            ('multi', ['invalid']),
            ('after', 'updated'),
        ]
    )

    with pytest.raises(ValueError) as excinfo:
        generate.apply_overwrites_to_context(context, overwrite_context)

    message = str(excinfo.value)
    assert 'flag could not be converted to a boolean' in message
    assert 'invalid provided for choice variable choice' in message
    assert 'provided for multi-choice variable multi' in message
    assert context['after'] == 'updated'


def test_apply_overwrites_keeps_choice_reorder_after_later_error() -> None:
    """Verify a valid choice reorder is retained when a later value is invalid."""
    context = OrderedDict(
        [
            ('choice', ['one', 'two']),
            ('multi', ['one', 'two']),
            ('after', 'before'),
        ]
    )
    overwrite_context = OrderedDict(
        [
            ('choice', 'two'),
            ('multi', ['invalid']),
            ('after', 'updated'),
        ]
    )

    with pytest.raises(ValueError, match='multi-choice variable multi'):
        generate.apply_overwrites_to_context(context, overwrite_context)

    assert context['choice'] == ['two', 'one']
    assert context['after'] == 'updated'


def test_generate_context_default_reports_all_invalid_overwrites(tmp_path) -> None:
    """Verify defaults warn once while applying valid values after invalid ones."""
    context_file = tmp_path / 'cookiecutter.json'
    context_file.write_text(
        '{"flag": true, "choice": ["one", "two"], '
        '"multi": ["one", "two"], "after": "before"}',
        encoding='utf-8',
    )

    with pytest.warns(UserWarning) as warning:
        generated_context = generate.generate_context(
            context_file=str(context_file),
            default_context=OrderedDict(
                [
                    ('flag', 'invalid'),
                    ('choice', 'invalid'),
                    ('multi', ['invalid']),
                    ('after', 'updated'),
                ]
            ),
        )

    message = str(warning[0].message)
    assert len(warning) == 1
    assert 'flag could not be converted to a boolean' in message
    assert 'invalid provided for choice variable choice' in message
    assert 'provided for multi-choice variable multi' in message
    assert generated_context['cookiecutter']['after'] == 'updated'


def test_generate_context_extra_context_wins_after_default_error(tmp_path) -> None:
    """Verify extra context retains precedence after invalid defaults are warned."""
    context_file = tmp_path / 'cookiecutter.json'
    context_file.write_text(
        '{"flag": true, "name": "base", '
        '"nested": {"enabled": true, "name": "base"}}',
        encoding='utf-8',
    )

    with pytest.warns(UserWarning, match='Invalid default received') as warning:
        generated_context = generate.generate_context(
            context_file=str(context_file),
            default_context=OrderedDict(
                [
                    ('flag', 'invalid-default'),
                    ('name', 'default'),
                    (
                        'nested',
                        OrderedDict(
                            [
                                ('enabled', 'invalid-nested'),
                                ('name', 'default-nested'),
                            ]
                        ),
                    ),
                ]
            ),
            extra_context=OrderedDict(
                [
                    ('flag', 'false'),
                    ('name', 'extra'),
                    ('nested', OrderedDict([('name', 'extra-nested')])),
                ]
            ),
        )

    assert len(warning) == 1
    assert generated_context['cookiecutter']['flag'] is False
    assert generated_context['cookiecutter']['name'] == 'extra'
    assert generated_context['cookiecutter']['nested'] == {
        'enabled': True,
        'name': 'extra-nested',
    }


def test_generate_context_extra_context_still_raises(tmp_path) -> None:
    """Verify invalid extra context remains a hard error."""
    context_file = tmp_path / 'cookiecutter.json'
    context_file.write_text(
        '{"flag": true, "choice": ["one", "two"], "after": "before"}',
        encoding='utf-8',
    )

    with pytest.raises(ValueError) as excinfo:
        generate.generate_context(
            context_file=str(context_file),
            extra_context=OrderedDict(
                [
                    ('flag', 'invalid'),
                    ('choice', 'invalid'),
                    ('after', 'updated'),
                ]
            ),
        )

    message = str(excinfo.value)
    assert 'flag could not be converted to a boolean' in message
    assert 'invalid provided for choice variable choice' in message


def test_apply_overwrites_continues_after_invalid_nested_overwrite() -> None:
    """Verify nested overwrites share the same per-entry error handling."""
    context = OrderedDict(
        [
            (
                'nested',
                OrderedDict([('flag', True), ('after', 'before')]),
            )
        ]
    )
    overwrite_context = OrderedDict(
        [
            (
                'nested',
                OrderedDict([('flag', 'invalid'), ('after', 'updated')]),
            )
        ]
    )

    with pytest.raises(ValueError, match='flag could not be converted to a boolean'):
        generate.apply_overwrites_to_context(context, overwrite_context)

    assert context['nested']['after'] == 'updated'
