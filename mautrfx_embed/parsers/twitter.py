from typing import Any

from ..resources.datastructures import BlogPost, Media, Facet, Poll, Choice
from ..resources.utils import Utilities


class Twitter:
    def __init__(self, utils: Utilities):
        self.utils = utils

    async def parse_preview(self, data: Any) -> BlogPost:
        """
        Parse JSON data from FxTwitter API
        :param data: JSON data
        :return: BlogPost object
        """
        if not data["code"] == 200:
            raise ValueError("Bad response")

        data = data["tweet"]
        videos, photos = await self._parse_media(data)
        translation = data.get("translation")

        return BlogPost(
            text=data["raw_text"]["text"],
            url=None,
            text_md=None,
            replies=await self.utils.parse_interaction(data["replies"]),
            reposts=await self.utils.parse_interaction(data["retweets"]),
            likes=await self.utils.parse_interaction(data["likes"]),
            views=await self.utils.parse_interaction(data["views"]),
            quotes=None,
            community_note=await self._parse_community_note(data),
            author_name=data["author"]["name"],
            author_name_md=data["author"]["name"],
            author_screen_name=data["author"]["screen_name"],
            author_url=data["author"]["url"],
            post_date=data["created_timestamp"],
            photos=photos,
            videos=videos,
            facets=await self._parse_facets(data),
            poll=await self._parse_poll(data),
            link=None,
            quote=await self.parse_quote(data),
            translation=translation["text"] if translation is not None else None,
            translation_lang=await self.parse_translation_lang(translation),
            qtype="twitter",
            name="✖️ X (Twitter)",
            sensitive=data.get("possibly_sensitive", False),
            spoiler_text=None
        )

    async def parse_quote(self, data: Any) -> BlogPost | None:
        """
        Parse JSON quote data from FxTwitter API
        :param data: JSON data of a quote
        :return: BlogPost object
        """
        quote = data.get("quote")
        if not quote:
            return None
        q_videos, q_photos = await self._parse_media(quote)
        translation = quote.get("translation")

        return BlogPost(
                text=quote["raw_text"]["text"],
                url=quote["url"],
                text_md=None,
                replies=None,
                reposts=None,
                likes=None,
                views=None,
                quotes=None,
                community_note=None,
                author_name=quote["author"]["name"],
                author_name_md=quote["author"]["name"],
                author_url=quote["author"]["url"],
                author_screen_name=quote["author"]["screen_name"],
                post_date=None,
                photos=q_photos,
                videos=q_videos,
                facets=await self._parse_facets(quote),
                poll=await self._parse_poll(quote),
                link=None,
                quote=await self._get_child_quote_info(quote.get("quote")),
                translation=translation["text"] if translation is not None else None,
                translation_lang=await self.parse_translation_lang(translation),
                qtype="twitter",
                name="✖️ X (Twitter)",
                sensitive=data.get("possibly_sensitive", False),
                spoiler_text=None
            )

    async def parse_translation_lang(self, translation: Any) -> str | None:
        if not translation:
            return None

        translation_lang = translation.get("source_lang_en")
        if translation_lang:
            return translation_lang

        translation_from = translation.get("source_lang", "")
        translation_to = translation.get("target_lang", "")
        if translation_from or translation_to:
            return f"{translation_from.upper() or '?'} to {translation_to.upper() or '?'}"

        return None

    async def _parse_community_note(self, data: Any) -> str:
        """
        Extract community note from JSON
        :param data: post's JSON data
        :return: community note text
        """
        community_note = data.get("community_note")
        if community_note is not None:
            return community_note["text"]
        return ""

    async def _parse_media(self, data: Any) -> tuple[list, list]:
        """
        Extract media attachments from JSON data
        :param data: post's JSON data
        :return: tuple containing lists of Media object with videos and photos
        """
        media = data.get("media")
        photos: list[Media] = []
        videos: list[Media] = []
        if media is not None:
            for elem in media["all"]:
                if elem["type"] in ["video", "gif"]:
                    video = Media(
                        width=elem["width"],
                        height=elem["height"],
                        url=elem["url"],
                        thumbnail_url=elem["thumbnail_url"],
                        filetype="v"
                    )
                    videos.append(video)
                elif elem["type"] == "photo":
                    photo = Media(
                        width=elem["width"],
                        height=elem["height"],
                        url=elem["url"],
                        thumbnail_url=None,
                        filetype="p"
                    )
                    photos.append(photo)
        return videos, photos

    async def _parse_poll(self, data: Any) -> Poll | None:
        """
        Extract poll data from JSON
        :param data: post's JSON data
        :return: Poll object
        """
        poll_raw = data.get("poll")
        if not poll_raw:
            return None
        choices: list[Choice] = []
        for option in poll_raw["choices"]:
            choice = Choice(
                label=option["label"],
                votes_count=option["count"],
                percentage=option["percentage"],
            )
            choices.append(choice)
        poll = Poll(
            ends_at=poll_raw["ends_at"],
            status=poll_raw["time_left_en"],
            total_voters=poll_raw["total_votes"],
            choices=choices
        )
        return poll

    async def _parse_facets(self, data: Any) -> list[Facet]:
        """
        Extract facets from JSON data
        :param data: post's JSON data
        :return: list of Facets
        """
        facets: list[Facet] = []
        facets_raw = data["raw_text"].get("facets")
        if facets_raw is not None:
            for fac in facets_raw:
                facet = None
                b_start = fac["indices"][0]
                b_end = fac["indices"][1]
                if fac["type"] in "url":
                    facet = Facet(
                        text=fac["display"],
                        url=fac["replacement"],
                        byte_start=b_start,
                        byte_end=b_end,
                    )
                elif fac["type"] == "mention":
                    facet = Facet(
                        text="@" + fac["original"],
                        url="https://x.com/" + fac["original"],
                        byte_start=b_start,
                        byte_end=b_end,
                    )
                elif fac["type"] == "hashtag":
                    facet = Facet(
                        text="#" + fac["original"],
                        url="https://x.com/hashtag/" + fac["original"],
                        byte_start=b_start,
                        byte_end=b_end,
                    )
                # Ignore 'media' type because API returns wrong indices in them
                if facet:
                    facets.append(facet)
            facets.sort(key=lambda f: f.byte_start)
        return facets

    async def _get_child_quote_info(self, quote: Any) -> BlogPost | None:
        """
        Return an information about quote inside quote
        :param quote:  JSON data of a quote
        :return: BlogPost object
        """
        if not quote:
            return None

        return BlogPost(
                text="<b>Quoted another post</b>",
                url=None,
                text_md="**Quoted another post**",
                replies=None,
                reposts=None,
                likes=None,
                views=None,
                quotes=None,
                community_note=None,
                author_name=None,
                author_name_md=None,
                author_url=None,
                author_screen_name=None,
                post_date=None,
                photos=[],
                videos=[],
                facets=[],
                poll=None,
                link=None,
                quote=None,
                translation=None,
                translation_lang=None,
                qtype="twitter",
                name=None,
                sensitive=False,
                spoiler_text=None
            )
