import os
import pytest

from athenacli.packages.completion_engine import (
    suggest_type, suggest_special, Column, Function, Alias, Keyword, Table,
    View, Special, TableFormat
)


def sorted_dicts(dicts):
    """input is a list of dicts."""
    return sorted(tuple(x.items()) for x in dicts)


def test_select_suggests_cols_with_visible_table_scope():
    suggestions = suggest_type('SELECT  FROM tabl', 'SELECT ')
    assert suggestions == (
        Column(tables=[(None, 'tabl', None)], drop_unique=None),
        Function(schema=None, filter=None),
        Alias(aliases=['tabl']),
        Keyword(last_token='SELECT'))


def test_select_suggests_cols_with_qualified_table_scope():
    suggestions = suggest_type('SELECT  FROM sch.tabl', 'SELECT ')
    assert suggestions == (
        Column(tables=[('sch', 'tabl', None)], drop_unique=None),
        Function(schema=None, filter=None),
        Alias(aliases=['tabl']),
        Keyword(last_token='SELECT'))

def test_join_suggests_cols_with_qualified_table_scope():
    expression = 'SELECT * FROM tabl a JOIN tabl b on a.'
    suggestions = suggest_type(expression, expression)

    assert suggestions == (
        Column(tables=((None, 'tabl', 'a'),), drop_unique=None),
        Table(schema='a'),
        View(schema='a'),
        Function(schema='a', filter=None))

@pytest.mark.parametrize('expression', [
    'SELECT * FROM tabl WHERE ',
    'SELECT * FROM tabl WHERE (',
    'SELECT * FROM tabl WHERE foo = ',
    'SELECT * FROM tabl WHERE bar OR ',
    'SELECT * FROM tabl WHERE foo = 1 AND ',
    'SELECT * FROM tabl WHERE (bar > 10 AND ',
    'SELECT * FROM tabl WHERE (bar AND (baz OR (qux AND (',
    'SELECT * FROM tabl WHERE 10 < ',
    'SELECT * FROM tabl WHERE foo BETWEEN ',
    'SELECT * FROM tabl WHERE foo BETWEEN foo AND ',
])
def test_where_suggests_columns_functions(expression):
    suggestions = suggest_type(expression, expression)
    assert suggestions == (
        Column(tables=[(None, 'tabl', None)], drop_unique=None),
        Function(schema=None, filter=None),
        Alias(aliases=['tabl']),
        Keyword(last_token='WHERE'))


@pytest.mark.parametrize('expression', ['\\T ', '\\T+ '])
def test_table_format_special_command_exact_match(expression):
    assert suggest_type(expression, expression) == (TableFormat(),)


@pytest.mark.parametrize('expression', ['\\ ', '\\+ '])
def test_table_format_does_not_match_backslash_substring(expression):
    assert suggest_type(expression, expression) == (Keyword(), Special())


def test_table_format_does_not_match_T_substring():
    assert suggest_special('T ') == (Keyword(), Special())


@pytest.mark.parametrize('col_list', ['', 'col1, '])
def test_join_using_suggests_common_columns_tuple(col_list):
    text = 'select * from abc inner join def using (' + col_list
    assert suggest_type(text, text) == (
        Column(tables=[(None, 'abc', None), (None, 'def', None)],
               drop_unique=True),
    )


@pytest.mark.parametrize('text, expected', [
    ('DROP TABLE schema_name.obj_name', Table(schema='schema_name')),
    ('DROP VIEW schema_name.obj_name', View(schema='schema_name')),
    ('DROP FUNCTION schema_name.obj_name', Function(schema='schema_name')),
    ('SHOW TBLPROPERTIES schema_name.obj_name', Table(schema='schema_name')),
])
def test_schema_qualified_object_suggests_tuple(text, expected):
    assert suggest_type(text, text) == (expected,)
