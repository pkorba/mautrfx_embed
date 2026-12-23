from time import strftime, localtime, gmtime

from .sharedfmt import SharedFmt
from ..resources.datastructures import ForumPost
from ..resources.utils import Utilities


class Forum:
    def __init__(self, utils: Utilities, fmt: SharedFmt):
        self.utils = utils
        self.fmt = fmt

    async def get_title(self, post: ForumPost, is_html: bool = True) -> str:
        """
        Get title of the post along with flair, information about user who posted it, and community
        :param post: ForumPost object
        :param is_html: True for HTML, False for Markdown
        :return: Title of the post
        """
        title = await self.fmt.get_link(post.url, post.title, is_html)
        user = ""
        sub = ""
        if post.author:
            user = await self.fmt.get_link(
                post.author_url,
                f"u/{post.author}",
                is_html
            )
        if post.sub:
            sub = await self.fmt.get_link(
                post.sub_url,
                post.sub,
                is_html
            )
        subtext = f"{user} on {sub} " if user and sub else ""
        if subtext and post.is_comment:
            subtext = f"comment by {subtext} "
        # HTML
        if is_html:
            flair = "<code>SPOILER</code> " if post.spoiler else ""
            flair += " ".join(f"<code>{fl.title()}</code>" for fl in post.flairs)
            subtext = f"<br>{subtext}" if subtext else ""
            return f"<p>{flair} <b>{title}</b>{subtext}</p>"
        # Markdown
        flair = "`SPOILER` " if post.spoiler else ""
        flair += " ".join(f"`{fl.title()}`" for fl in post.flairs)
        subtext = f"  \n> {subtext}" if subtext else ""
        return f"> {flair} **{title}**{subtext}  \n>  \n"

    async def get_text(self, data: ForumPost, is_html: bool = True) -> str:
        """
        Get text content of the post. Content is wrapped in 'details' HTML element if the content
        is longer that 'forum_max_length'
        :param data: ForumPost data
        :param is_html: True for HTML, False for Markdown
        :return: Post text content
        """
        if not data.text or data.spoiler or data.skip_content:
            return ""
        if is_html:
            if len(data.text) > self.utils.config["forum_max_length"]:
                link_type = "Comment" if data.is_comment else "Post"
                return (
                    f"<details><summary><b>{link_type} content:</b> </summary>"
                    f"<br>{data.text}</details>"
                )
            return data.text
        return f"> {data.text_md.replace("\n", "\n> ")}  \n>  \n"

    async def get_interactions(self, data: ForumPost, is_html: bool = True) -> str:
        """
        Get number of user interactions with the post/comment
        :param data: ForumPost object
        :param is_html: True for HTML, False for Markdown
        :return: Number of user interactions with the post/comment
        """
        text = []
        if data.upvotes:
            text.append(f"⬆️ {data.upvotes}")
        if data.downvotes:
            text.append(f"⬇️ {data.downvotes}")
        if data.comments:
            text.append(f"💬 {data.comments}")

        if text:
            # HTML
            if is_html:
                return f"<p><b>{" ".join(text)}</b></p>"
            # Markdown
            return f"> **{" ".join(text)}**  \n>  \n"
        return ""

    async def get_event(self, data: ForumPost, is_html: bool = True) -> str:
        """
        Get event content of the post
        :param data: ForumPost data
        :param is_html: True for HTML, False for Markdown
        :return: Event text content
        """
        if not data.event:
            return ""

        event = data.event
        text = ""
        prefix = "" if is_html else "> "

        if event.start or event.end:
            text += "<b>When:</b><br>" if is_html else f"> **When:**  \n{prefix}"
            text += f"{await self._get_time(event.start)}"
            text += f" – {await self._get_time(event.end)}" if event.end else ""
            text += "<br><br>" if is_html else "  \n>  \n"

        if event.online:
            text += "<b>Online Event:</b><br>" if is_html else "> **Online Event:**  \n"
            text += f"{prefix}{event.online_link}"
            text += "<br><br>" if is_html else "  \n>  \n"
        else:
            text += "<b>Location:</b><br>" if is_html else f"> **Location:**  \n{prefix}"
            text += event.location.address or ""
            text += (
                f"{'<br>' if is_html else '  \n'}{prefix}"
                if event.location.address and (event.location.city or event.location.country)
                else ""
            )
            text += event.location.city or ""
            text += ", " if event.location.city and event.location.country else ""
            text += event.location.country or ""
            text += "<br><br>" if is_html else "  \n>  \n"

        if event.max_attendees:
            text += "<b>Max Attendees:</b><br>" if is_html else "> **Max Attendees:**  \n"
            text += f"{prefix}{event.max_attendees}"
            text += "<br><br>" if is_html else "  \n>  \n"

        if event.join_mode:
            text += "<b>Join Mode:</b><br>" if is_html else "> **Join Mode:**  \n"
            text += f"{prefix}{event.join_mode.title()}"
            text += "<br><br>" if is_html else "  \n>  \n"

        return text

    async def _get_time(self, timestamp: int) -> str:
        """
        Get date and time of an event
        :param timestamp: Unix timestamp
        :return: Date and time, e.g. 'Fri., 25 Sep 2026, 12:00 GMT'
        """
        if not timestamp:
            return ""

        time_s = localtime(timestamp) if self.utils.config["localtime"] else gmtime(timestamp)
        return strftime("%a., %d %b %Y, %H:%M %Z", time_s)
