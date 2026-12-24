import re
import xml.etree.ElementTree as etree

from markdown.blockprocessors import BlockProcessor
from markdown.extensions import Extension
from markdown.inlinepatterns import InlineProcessor


class SpoilerInlineProcessor(InlineProcessor):
    def handleMatch(self, m, data):
        el = etree.Element('span')
        el.set("data-mx-spoiler", "")
        el.text = m.group(1)
        return el, m.start(0), m.end(0)


class SpoilerBlockProcessor(BlockProcessor):
    def __init__(self, parser):
        super().__init__(parser)
        max_indent = self.tab_length - 1

        self.OPEN_RE = re.compile(
            rf'^[ ]{{0,{max_indent}}}::: spoiler(?:[ \t]+(.*?))?[ \t]*$',
            re.MULTILINE | re.IGNORECASE,
        )
        self.CLOSE_RE = re.compile(
            rf'^[ ]{{0,{max_indent}}}:::[ \t]*$',
            re.MULTILINE,
        )

    def test(self, parent, block):
        return self.OPEN_RE.match(block) is not None

    def run(self, parent, blocks):
        source = "\n\n".join(blocks)

        opening = self.OPEN_RE.match(source)
        if opening is None:
            return False

        closing = self.CLOSE_RE.search(source, opening.end())
        if closing is None:
            return False  # No closing :::; leave the input unchanged.

        title = (opening.group(1) or "Spoiler").strip()
        body = source[opening.end():closing.start()].lstrip("\n")
        remainder = source[closing.end():].lstrip("\n")

        details = etree.SubElement(parent, "details")
        summary = etree.SubElement(details, "summary")
        summary.text = title

        self.parser.parseChunk(details, body)

        # Consume the spoiler and leave any following content for Markdown.
        blocks[:] = remainder.split("\n\n") if remainder else []
        return True


class SpoilerExtension(Extension):
    def extendMarkdown(self, md):
        INLINE_SPOILER_PIPE = r"\|\|(.*?)\|\|"
        md.inlinePatterns.register(
            SpoilerInlineProcessor(INLINE_SPOILER_PIPE, md),
            'spoiler_pipe',
            175,
        )

        INLINE_SPOILER_REDDIT = r">!(.*?)!<"
        md.inlinePatterns.register(
            SpoilerInlineProcessor(INLINE_SPOILER_REDDIT, md),
            'spoiler_reddit',
            175,
        )

        md.parser.blockprocessors.register(
            SpoilerBlockProcessor(md.parser),
            "spoiler",
            75,
        )
