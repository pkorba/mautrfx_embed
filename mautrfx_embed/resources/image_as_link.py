import re

from markdown.extensions import Extension
from markdown.preprocessors import Preprocessor


class ImageAsLinkPreprocessor(Preprocessor):
    EMPTY_LINK = re.compile(r"\[]\((.+?)\)")

    def run(self, lines):
        result = []

        for line in lines:
            line = line.replace("![", "[")
            line = self.EMPTY_LINK.sub(r"[🔗IMAGE](\1)", line)
            result.append(line)

        return result


class ImageAsLinkExtension(Extension):
    def extendMarkdown(self, md):
        md.preprocessors.register(
            ImageAsLinkPreprocessor(md),
            "image_as_link",
            25,
        )
