import re

from src.models.state import ProcessResult, ProcessStep


class TranslationParser:
    @staticmethod
    def parse(response_text: str) -> ProcessResult:
        result = TranslationParser._parse_standard(response_text)
        if result and result.translation:
            return result

        result = TranslationParser._parse_lenient(response_text)
        if result and result.translation:
            return result

        return ProcessResult(
            original="",
            translation=response_text.strip(),
            steps=[ProcessStep(step=1, description="直接输出", grammar_point="无")],
        )

    @staticmethod
    def _parse_standard(text: str) -> ProcessResult | None:
        result = ProcessResult()
        m = re.search(r'原文[：:]\s*(.+?)(?:\n|$)', text)
        if m:
            result.original = m.group(1).strip()

        m = re.search(r'注音[：:]\s*(.+?)(?:\n|$)', text)
        if m:
            result.furigana = m.group(1).strip()

        m = re.search(r'译文[：:]\s*(.+?)(?:\n|$)', text)
        if m:
            result.translation = m.group(1).strip()

        step_pattern = re.findall(
            r'(?:^|\n)\s*(\d+)[.、]\s*(.*?)\s*语法[：:]\s*(.*?)(?=\n\s*\d+[.、]|\Z)',
            text,
            re.DOTALL,
        )
        for num, desc, gp in step_pattern:
            result.steps.append(
                ProcessStep(
                    step=int(num),
                    description=desc.strip().replace("\n", " "),
                    grammar_point=gp.strip().replace("\n", " "),
                )
            )

        if result.translation:
            return result
        return None

    @staticmethod
    def _parse_lenient(text: str) -> ProcessResult | None:
        result = ProcessResult()
        m = re.search(r'译文[：:]\s*(.+?)(?:\n过程|$)', text, re.DOTALL)
        if m:
            result.translation = m.group(1).strip()
            return result
        return None
