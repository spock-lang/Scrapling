from scrapling.core._types import Any, Dict


def _escape_css_ident(value: str) -> str:
    """Escape a string as a CSS identifier per CSSOM CSS.escape()."""
    if not value:
        return ""
    out = []
    length = len(value)
    for i, ch in enumerate(value):
        code = ord(ch)
        if code == 0x0000:
            out.append("\ufffd")
        elif (
            (0x0001 <= code <= 0x001F)
            or code == 0x007F
            or (i == 0 and 0x0030 <= code <= 0x0039)
            or (i == 1 and 0x0030 <= code <= 0x0039 and value[0] == "-")
        ):
            out.append(f"\\{code:x} ")
        elif i == 0 and length == 1 and ch == "-":
            out.append("\\-")
        elif (
            code >= 0x0080
            or ch in ("-", "_")
            or (0x0030 <= code <= 0x0039)
            or (0x0041 <= code <= 0x005A)
            or (0x0061 <= code <= 0x007A)
        ):
            out.append(ch)
        else:
            out.append(f"\\{ch}")
    return "".join(out)


def _xpath_literal(value: str) -> str:
    """Safely quote a string literal for use in XPath 1.0."""
    if "'" not in value:
        return f"'{value}'"
    if '"' not in value:
        return f'"{value}"'
    parts = value.split("'")
    tokens = []
    for idx, part in enumerate(parts):
        if part:
            tokens.append(f"'{part}'")
        if idx < len(parts) - 1:
            tokens.append('"' + "'" + '"')
    return f"concat({', '.join(tokens)})"


class SelectorsGeneration:
    """
    Functions for generating selectors
    Trying to generate selectors like Firefox or maybe cleaner ones!? Ehm
    Inspiration: https://searchfox.org/mozilla-central/source/devtools/shared/inspector/css-logic.js#591
    """

    # Note: This is a mixin class meant to be used with Selector.
    # The methods access Selector attributes (._root, .parent, .attrib, .tag, etc.)
    # through self, which will be a Selector instance at runtime.

    def _general_selection(self: Any, selection: str = "css", full_path: bool = False) -> str:
        """Generate a selector for the current element.
        :return: A string of the generated selector.
        """
        if self._is_text_node(self._root):
            return ""

        selectorPath = []
        target = self
        css = selection.lower() == "css"
        while target is not None:
            if target.parent:
                if target.attrib.get("id"):
                    # id is enough
                    elem_id = target.attrib["id"]
                    if css:
                        part = f"#{_escape_css_ident(elem_id)}"
                    elif full_path:
                        part = f"*[@id={_xpath_literal(elem_id)}]"
                    else:
                        part = f"[@id={_xpath_literal(elem_id)}]"
                    selectorPath.append(part)
                    if not full_path:
                        return " > ".join(reversed(selectorPath)) if css else "//*" + "/".join(reversed(selectorPath))
                else:
                    part = f"{target.tag}"
                    # We won't use classes anymore because I some websites share exact classes between elements
                    # classes = target.attrib.get('class', '').split()
                    # if classes and css:
                    #     part += f".{'.'.join(classes)}"
                    # else:
                    counter: Dict[str, int] = {}
                    position = 1
                    for child in target.parent.children:
                        counter.setdefault(child.tag, 0)
                        counter[child.tag] += 1
                        if child._root == target._root:
                            position = counter[child.tag]

                    if counter[target.tag] > 1:
                        part += f":nth-of-type({position})" if css else f"[{position}]"

                    selectorPath.append(part)
                target = target.parent
                if target is None or target.tag == "html":
                    return " > ".join(reversed(selectorPath)) if css else "//" + "/".join(reversed(selectorPath))
            else:
                if not selectorPath and target.tag:
                    selectorPath.append(target.tag)
                break

        return " > ".join(reversed(selectorPath)) if css else "//" + "/".join(reversed(selectorPath))

    @property
    def generate_css_selector(self: Any) -> str:
        """Generate a CSS selector for the current element
        :return: A string of the generated selector.
        """
        return self._general_selection()

    @property
    def generate_full_css_selector(self: Any) -> str:
        """Generate a complete CSS selector for the current element
        :return: A string of the generated selector.
        """
        return self._general_selection(full_path=True)

    @property
    def generate_xpath_selector(self: Any) -> str:
        """Generate an XPath selector for the current element
        :return: A string of the generated selector.
        """
        return self._general_selection("xpath")

    @property
    def generate_full_xpath_selector(self: Any) -> str:
        """Generate a complete XPath selector for the current element
        :return: A string of the generated selector.
        """
        return self._general_selection("xpath", full_path=True)
