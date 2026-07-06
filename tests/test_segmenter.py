import unittest

from live_caption_clipboard.segmenter import QuestionSegmenter, is_question_sentence


class QuestionSegmenterTests(unittest.TestCase):
    def test_question_mark_creates_segment(self) -> None:
        segmenter = QuestionSegmenter()

        drafts = segmenter.push(
            "We covered the setup. What should we do next?",
            language="en",
            started_at=1.0,
            ended_at=2.0,
        )

        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].text, "We covered the setup. What should we do next?")
        self.assertEqual(drafts[0].question_text, "What should we do next?")

    def test_chinese_question_tail_creates_segment(self) -> None:
        sentence = "\u6211\u4eec\u73b0\u5728\u5f00\u59cb\u53ef\u4ee5\u5417\u3002"
        text = "\u5148\u4ecb\u7ecd\u80cc\u666f\u3002" + sentence
        self.assertTrue(is_question_sentence(sentence))

        segmenter = QuestionSegmenter()
        drafts = segmenter.push(text, language="zh", started_at=1.0, ended_at=2.0)

        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].text, text)

    def test_cross_chunk_buffer_until_question(self) -> None:
        segmenter = QuestionSegmenter()

        self.assertEqual(
            segmenter.push("Here is the context", language="en", started_at=1.0, ended_at=2.0),
            [],
        )
        drafts = segmenter.push("and why does it matter?", language="en", started_at=2.0, ended_at=3.0)

        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].text, "Here is the context and why does it matter?")
        self.assertEqual(segmenter.pending_text(), "")

    def test_question_without_punctuation_can_create_segment(self) -> None:
        segmenter = QuestionSegmenter()
        text = "\u80cc\u666f\u5df2\u7ecf\u8bf4\u5b8c\u4e86 \u4f60\u89c9\u5f97\u53ef\u4ee5\u5417"

        drafts = segmenter.push(text, language="zh", started_at=1.0, ended_at=2.0)

        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].question_text, text)

    def test_no_question_stays_buffered(self) -> None:
        segmenter = QuestionSegmenter()

        drafts = segmenter.push("This is only a statement.", language="en", started_at=1.0, ended_at=2.0)

        self.assertEqual(drafts, [])
        self.assertEqual(segmenter.pending_text(), "This is only a statement.")

    def test_standalone_question_mark_is_ignored(self) -> None:
        segmenter = QuestionSegmenter()

        drafts = segmenter.push("?", language=None, started_at=1.0, ended_at=2.0)

        self.assertEqual(drafts, [])
        self.assertEqual(segmenter.pending_text(), "")

    def test_question_mark_chunk_completes_existing_text(self) -> None:
        segmenter = QuestionSegmenter()

        first = segmenter.push(
            "\u8fd9\u4e2a\u65b9\u6848\u9700\u8981\u8c03\u6574",
            language="zh",
            started_at=1.0,
            ended_at=2.0,
        )
        second = segmenter.push("\uff1f", language="zh", started_at=2.0, ended_at=3.0)

        self.assertEqual(first, [])
        self.assertEqual(len(second), 1)
        self.assertEqual(
            second[0].text,
            "\u8fd9\u4e2a\u65b9\u6848\u9700\u8981\u8c03\u6574\uff1f",
        )

    def test_late_question_mark_after_tail_question_is_not_queued_alone(self) -> None:
        segmenter = QuestionSegmenter()

        first = segmenter.push(
            "\u4f60\u662f\u600e\u4e48\u53bb\u89e3\u51b3\u7684\u5462",
            language="zh",
            started_at=1.0,
            ended_at=2.0,
        )
        second = segmenter.push("?", language="zh", started_at=2.0, ended_at=3.0)

        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual(segmenter.pending_text(), "")
