import pytest

from scrapling import Selector


@pytest.mark.parametrize(
    "elem_id",
    [
        "a.b",
        "c:d",
        "123",
        "-0abc",
        "foo bar",
        "a'b",
        'a"b',
        "a'b\"c",
        "x[0]#y",
    ],
)
@pytest.mark.parametrize("selection", ["css", "xpath"])
@pytest.mark.parametrize("full_path", [False, True])
def test_generated_selectors_round_trip_special_ids(elem_id, selection, full_path):
    escaped_attr = elem_id.replace("&", "&amp;").replace('"', "&quot;")
    page = Selector(f'<html><body><div id="{escaped_attr}"><span>target</span></div></body></html>')
    div = page.css("div").first
    span = page.css("span").first

    prop = f"generate_{'full_' if full_path else ''}{selection}_selector"
    for target in (div, span):
        generated = getattr(target, prop)
        matches = getattr(page, selection)(generated)
        assert len(matches) == 1, f"{prop} produced {generated!r}, matched {len(matches)}"
        assert matches.first._root is target._root


@pytest.mark.parametrize("selection", ["css", "xpath"])
@pytest.mark.parametrize("full_path", [False, True])
def test_generated_selectors_for_root_html_element(selection, full_path):
    page = Selector("<html><body><p>hi</p></body></html>")
    html_el = page.css("html").first
    prop = f"generate_{'full_' if full_path else ''}{selection}_selector"

    generated = getattr(html_el, prop)
    assert generated
    matches = getattr(page, selection)(generated)
    assert len(matches) == 1
    assert matches.first._root is html_el._root
