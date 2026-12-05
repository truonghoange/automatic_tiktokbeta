"""Script & storyboard generator supporting offline templates, Codex CLI, OpenAI, and Gemini."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from tiktok_auto.models import (
    ChartBarItem,
    LanguageCode,
    LicenseInfo,
    LicenseType,
    MarketCode,
    SceneSection,
    SceneSpec,
    VideoProjectSpec,
    VisualType,
)


def _slugify(value: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in value).strip("_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned[:48] or "tiktok_video"


def build_template_project(
    topic: str,
    market: MarketCode = MarketCode.JP,
    language: LanguageCode | None = None,
    niche: str = "trivia_data",
    project_id: str | None = None,
) -> VideoProjectSpec:
    """Generate a ready-to-edit, >65s compliant VideoProjectSpec locally with zero API cost."""
    lang = language or {
        MarketCode.JP: LanguageCode.JA,
        MarketCode.KR: LanguageCode.KO,
        MarketCode.US: LanguageCode.EN,
        MarketCode.UK: LanguageCode.EN,
        MarketCode.DE: LanguageCode.DE,
        MarketCode.FR: LanguageCode.FR,
        MarketCode.BR: LanguageCode.PT,
        MarketCode.MX: LanguageCode.ES,
    }.get(market, LanguageCode.EN)

    pid = project_id or f"{market.value.lower()}_{_slugify(topic)}"
    orig_license = LicenseInfo(
        license_type=LicenseType.ORIGINAL,
        source_name="Self-authored script & programmatic visuals",
    )

    if lang == LanguageCode.JA:
        scenes = [
            SceneSpec(
                scene_id="s01_hook",
                section=SceneSection.HOOK,
                narration=f"{topic}、9割が誤解しています。3つ目が衝撃です。",
                on_screen_title=f"{topic}の意外な真実",
                on_screen_subtitle="9割が見落とす3つのポイント",
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#FF3B5C",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s02_setup",
                section=SceneSection.SETUP,
                narration=f"普段何気なく見ている{topic}ですが、データと歴史を並べると、私たちの直感とは逆の仕組みが働いていることが分かります。",
                on_screen_title="なぜ誤解されやすいのか？",
                on_screen_bullets=[
                    "直感と実際のデータにズレがある",
                    "古い常識がそのまま広まっている",
                    "背景の仕組みを知ると見方が変わる",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#38BDF8",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s03_quiz",
                section=SceneSection.COUNTDOWN,
                narration="ここで簡単なクイズです。次の3つのうち、実際に一番影響が大きい要素はどれでしょうか？3秒考えてみてください。",
                on_screen_title="3秒クイズ",
                on_screen_subtitle="一番影響が大きいのはどれ？",
                on_screen_bullets=["A: 初期コストと時間", "B: 継続時の仕組みと効率", "C: 一時的なトレンド効果"],
                visual_type=VisualType.QUIZ_CARD,
                countdown_seconds=3,
                accent_color="#F59E0B",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s04_point1",
                section=SceneSection.BODY,
                narration="1つ目のポイントは構造の違いです。表面的な数字だけを見ると小さく感じますが、積み重なることで1年後には大きな差になります。",
                on_screen_title="ポイント①：構造の違い",
                on_screen_bullets=[
                    "短期では差が見えにくい",
                    "反復によって差が指数的に広がる",
                    "最初に設計したルールが結果を左右する",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#10B981",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s05_data",
                section=SceneSection.BODY,
                narration="2つ目はデータ比較です。こちらのグラフのように、工夫の有無だけで成果の維持率に2倍以上の開きが出ることが確認されています。",
                on_screen_title="比較データ（イメージ）",
                on_screen_subtitle="仕組み化あり vs なし",
                visual_type=VisualType.DATA_BAR_CHART,
                chart_items=[
                    ChartBarItem(label="仕組み化あり", value=82, unit="%", highlight=True),
                    ChartBarItem(label="一部自動化", value=54, unit="%", highlight=False),
                    ChartBarItem(label="手作業のみ", value=31, unit="%", highlight=False),
                ],
                accent_color="#FF3B5C",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s06_point2",
                section=SceneSection.BODY,
                narration="特に日本市場では、情報の正確さと見やすさが重視されます。無理に誇張せず、根拠と結論を丁寧に整理する方が最後まで視聴されやすい傾向があります。",
                on_screen_title="ポイント②：見やすさと信頼性",
                on_screen_bullets=[
                    "結論を先に示し、理由を順番に解説",
                    "文字は大きく・余白を確保して読みやすく",
                    "出典や根拠を明記して信頼を高める",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#8B5CF6",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s07_payoff",
                section=SceneSection.PAYOFF,
                narration="そして一番意外な3つ目。先ほどのクイズの正解はBの「継続時の仕組み」です。才能や運よりも、毎日迷わず回せる設計こそが最大の差を生みます。",
                on_screen_title="正解：B（継続時の仕組み）",
                on_screen_subtitle="一番重要な3つ目の理由",
                on_screen_bullets=[
                    "一発の当たりより再現性を優先",
                    "チェックリストで品質のブレを防止",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#F59E0B",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s08_cta",
                section=SceneSection.CTA,
                narration=f"今回の{topic}のまとめ、あなたはいくつ知っていましたか？気になったテーマがあればコメントで教えてください。後で見返せるように保存もおすすめです。",
                on_screen_title="あなたはいくつ知っていた？",
                on_screen_subtitle="コメントで教えてください",
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#FF3B5C",
                license=orig_license,
            ),
        ]
        voice = "ja-JP-NanamiNeural"
        hashtags = ["#雑学", "#豆知識", "#解説", "#学び"]
    elif lang == LanguageCode.KO:
        scenes = [
            SceneSpec(
                scene_id="s01_hook",
                section=SceneSection.HOOK,
                narration=f"{topic}, 대부분 착각합니다. 세 번째가 핵심입니다.",
                on_screen_title=f"{topic}의 의외의 진실",
                on_screen_subtitle="대부분 놓치는 핵심 3가지",
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#FF3B5C",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s02_setup",
                section=SceneSection.SETUP,
                narration=f"평소 당연하게 여겼던 {topic}이지만 실제 데이터와 원리를 살펴보면 우리가 알고 있던 상식과 정반대의 결과가 나타납니다.",
                on_screen_title="왜 착각하기 쉬울까?",
                on_screen_bullets=[
                    "직관과 실제 데이터의 차이",
                    "오래된 정보가 그대로 퍼진 경우",
                    "핵심 구조를 알면 판단이 달라짐",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#38BDF8",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s03_quiz",
                section=SceneSection.COUNTDOWN,
                narration="잠깐 3초 퀴즈입니다. 다음 세 가지 중 실제 결과에 가장 큰 영향을 미치는 요소는 무엇일까요?",
                on_screen_title="3초 퀴즈",
                on_screen_subtitle="가장 큰 영향을 주는 요소는?",
                on_screen_bullets=["A: 초기 비용", "B: 반복 가능한 구조", "C: 일시적인 유행"],
                visual_type=VisualType.QUIZ_CARD,
                countdown_seconds=3,
                accent_color="#F59E0B",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s04_point1",
                section=SceneSection.BODY,
                narration="첫 번째는 구조의 차이입니다. 하루 이틀은 비슷해 보여도 한 달 이상 누적되면 결과의 격차가 크게 벌어집니다.",
                on_screen_title="포인트 1: 구조의 차이",
                on_screen_bullets=[
                    "단기적으로는 차이가 작아 보임",
                    "누적될수록 격차가 빠르게 확대",
                    "초기 기준 설계가 핵심",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#10B981",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s05_data",
                section=SceneSection.BODY,
                narration="두 번째는 비교 데이터입니다. 화면의 그래프처럼 체계적인 방식을 적용한 쪽이 유지율에서 두 배 이상 앞서는 경향을 보입니다.",
                on_screen_title="유지율 비교 (예시)",
                on_screen_subtitle="체계적 방식 vs 단순 반복",
                visual_type=VisualType.DATA_BAR_CHART,
                chart_items=[
                    ChartBarItem(label="체계적 설계", value=84, unit="%", highlight=True),
                    ChartBarItem(label="부분 적용", value=52, unit="%", highlight=False),
                    ChartBarItem(label="단순 방식", value=29, unit="%", highlight=False),
                ],
                accent_color="#FF3B5C",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s06_point2",
                section=SceneSection.BODY,
                narration="특히 짧은 영상에서는 첫 5초 안에 핵심 질문을 던지고, 군더더기 없이 근거를 보여주는 구성이 끝까지 시청되는 비율을 높입니다.",
                on_screen_title="포인트 2: 5초 집중과 근거",
                on_screen_bullets=[
                    "첫 5초에 명확한 질문 제시",
                    "시각 자료와 숫자로 설득력 강화",
                    "끝까지 볼 이유를 단계별로 배치",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#8B5CF6",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s07_payoff",
                section=SceneSection.PAYOFF,
                narration="가장 중요한 세 번째, 아까 퀴즈의 정답은 B '반복 가능한 구조'입니다. 운보다 재현 가능한 기준이 장기적인 차이를 만듭니다.",
                on_screen_title="정답: B (반복 가능한 구조)",
                on_screen_subtitle="세 번째 핵심 이유",
                on_screen_bullets=[
                    "재현 가능한 체크리스트 운영",
                    "데이터 기록 후 빠르게 개선",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#F59E0B",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s08_cta",
                section=SceneSection.CTA,
                narration=f"오늘 정리한 {topic} 내용 중 몇 가지를 알고 계셨나요? 다음으로 궁금한 주제가 있다면 댓글로 남겨 주세요.",
                on_screen_title="몇 가지나 알고 계셨나요?",
                on_screen_subtitle="댓글로 다음 주제를 남겨 주세요",
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#FF3B5C",
                license=orig_license,
            ),
        ]
        voice = "ko-KR-SunHiNeural"
        hashtags = ["#상식", "#지식", "#정보", "#팩트체크"]
    else:
        scenes = [
            SceneSpec(
                scene_id="s01_hook",
                section=SceneSection.HOOK,
                narration=(
                    f"Most people completely misunderstand {topic}, and the third reason "
                    "explains why the usual advice backfires."
                ),
                on_screen_title=f"The Truth About {topic}",
                on_screen_subtitle="3 insights most people miss",
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#FF3B5C",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s02_setup",
                section=SceneSection.SETUP,
                narration=(
                    f"When you look past viral headlines about {topic} and examine the "
                    "actual numbers, a surprising pattern appears right away."
                ),
                on_screen_title="Why Common Advice Fails",
                on_screen_bullets=[
                    "Surface numbers hide retention mechanics",
                    "Outdated assumptions still circulate",
                    "Structure beats one-off luck",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#38BDF8",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s03_quiz",
                section=SceneSection.COUNTDOWN,
                narration=(
                    "Quick three-second test: which of these three factors has the largest "
                    "impact on long-term results? Lock in your guess now."
                ),
                on_screen_title="3-Second Check",
                on_screen_subtitle="Which factor matters most?",
                on_screen_bullets=["A: Upfront spend", "B: Repeatable system", "C: One viral spike"],
                visual_type=VisualType.QUIZ_CARD,
                countdown_seconds=3,
                accent_color="#F59E0B",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s04_point1",
                section=SceneSection.BODY,
                narration=(
                    "First is compounding structure. Small differences in workflow look minor "
                    "on day one, yet after thirty iterations they completely separate winners from dropouts."
                ),
                on_screen_title="Point 1: Compounding Structure",
                on_screen_bullets=[
                    "Tiny gains multiply across 30+ outputs",
                    "Clear templates prevent quality drift",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#10B981",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s05_data",
                section=SceneSection.BODY,
                narration=(
                    "Second is measured retention. In structured comparisons like this chart, "
                    "systematic workflows sustain more than double the consistency of ad-hoc attempts."
                ),
                on_screen_title="Consistency Comparison",
                on_screen_subtitle="Illustrative benchmark",
                visual_type=VisualType.DATA_BAR_CHART,
                chart_items=[
                    ChartBarItem(label="Structured", value=82, unit="%", highlight=True),
                    ChartBarItem(label="Hybrid", value=55, unit="%", highlight=False),
                    ChartBarItem(label="Ad-Hoc", value=30, unit="%", highlight=False),
                ],
                accent_color="#FF3B5C",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s06_point2",
                section=SceneSection.BODY,
                narration=(
                    "Audience trust also compounds. Original commentary backed by verifiable data "
                    "keeps viewers watching past the sixty-second mark and drives search discovery."
                ),
                on_screen_title="Point 2: Original Value & Search",
                on_screen_bullets=[
                    "Answer a real search question clearly",
                    "Visual changes every 6 to 8 seconds",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#8B5CF6",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s07_payoff",
                section=SceneSection.PAYOFF,
                narration=(
                    "And the answer to our quiz is B: a repeatable system. When every script "
                    "passes a strict quality checklist before publishing, results become measurable."
                ),
                on_screen_title="Answer: B (Repeatable System)",
                on_screen_subtitle="The decisive 3rd factor",
                on_screen_bullets=[
                    "Measure 5s retention & completion rate",
                    "Iterate only on proven formats",
                ],
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#F59E0B",
                license=orig_license,
            ),
            SceneSpec(
                scene_id="s08_cta",
                section=SceneSection.CTA,
                narration=(
                    f"Did you pick the right answer about {topic}? Drop the next topic you want "
                    "broken down in the comments and save this for reference."
                ),
                on_screen_title="Did You Guess Right?",
                on_screen_subtitle="Comment the next topic to break down",
                visual_type=VisualType.SLIDE_CARD,
                accent_color="#FF3B5C",
                license=orig_license,
            ),
        ]
        voice = "en-US-AndrewNeural"
        hashtags = ["#facts", "#explained", "#data", "#learnontiktok"]

    return VideoProjectSpec(
        project_id=pid,
        title=topic,
        market=market,
        language=lang,
        niche=niche,
        format_type="trivia_quiz_data",
        target_duration_sec=68.0,
        uses_realistic_ai_media=False,
        ai_disclosure_required=False,
        tts_provider="offline_mock",
        tts_voice=voice,
        caption=f"{topic} {' '.join(hashtags)}",
        hashtags=hashtags,
        scenes=scenes,
        metadata={"generator": "template_v1"},
    )


def _to_strict_json_schema(schema: dict) -> dict:
    """Normalize a Pydantic JSON schema to satisfy OpenAI/Codex strict structured outputs."""
    import copy

    strict = copy.deepcopy(schema)

    def _walk(node: object) -> None:
        if isinstance(node, list):
            for item in node:
                _walk(item)
            return
        if not isinstance(node, dict):
            return

        # OpenAI strict mode forbids keywords alongside $ref
        if "$ref" in node:
            ref_val = node["$ref"]
            node.clear()
            node["$ref"] = ref_val
            return

        if node.get("type") == "object" or "properties" in node:
            props = node.get("properties")
            if isinstance(props, dict):
                # Drop open-ended dict fields (e.g. metadata) not allowed under strict mode
                for key in list(props.keys()):
                    prop_val = props[key]
                    if (
                        isinstance(prop_val, dict)
                        and prop_val.get("type") == "object"
                        and "properties" not in prop_val
                    ):
                        del props[key]
                node["required"] = list(props.keys())
                for prop_val in props.values():
                    _walk(prop_val)
            node["additionalProperties"] = False

        for key in ("items", "anyOf", "oneOf", "allOf", "$defs"):
            if key in node:
                val = node[key]
                if isinstance(val, dict) and key == "$defs":
                    for def_val in val.values():
                        _walk(def_val)
                else:
                    _walk(val)

    _walk(strict)
    return strict


def generate_via_codex_cli(
    topic: str,
    market: MarketCode,
    language: LanguageCode,
    niche: str,
    model: str | None = None,
    timeout: int = 180,
) -> VideoProjectSpec:
    """Delegate structured >60s VideoProjectSpec drafting to local OpenAI `codex exec` CLI."""
    codex_bin = shutil.which("codex")
    if not codex_bin:
        raise RuntimeError("Codex CLI (`codex`) not found on PATH.")

    schema = _to_strict_json_schema(VideoProjectSpec.model_json_schema())
    prompt = (
        f"Create an original, high-retention >65-second TikTok Creator Rewards VideoProjectSpec JSON "
        f"for market={market.value}, language={language.value}, niche={niche}, topic='{topic}'.\n"
        "Requirements:\n"
        "- 8 to 10 scenes, total spoken duration 65 to 78 seconds (strictly >62s, aim >=65s).\n"
        "- First scene must be section='hook' (3-6 seconds, concise) maximizing 5-second retention.\n"
        "- Mix visual_type across slide_card, quiz_card, and data_bar_chart.\n"
        "- Every scene must have license.license_type='original' (no re-uploaded or copyrighted sources).\n"
        "- Use tts_provider='voicevox' for JP (include 'VOICEVOX:ずんだもん' in caption), 'supertonic' for KR, or 'kokoro' for EN.\n"
        "- Use natural native phrasing (proper polite tone for Japanese/Korean).\n"
        "- Output ONLY valid JSON conforming strictly to the provided JSON Schema."
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        schema_path = tmp / "schema.json"
        out_path = tmp / "project.json"
        schema_path.write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")

        cmd = [
            codex_bin,
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--output-schema",
            str(schema_path),
            "-o",
            str(out_path),
        ]
        if model:
            cmd.extend(["-m", model])
        else:
            cmd.append("--ignore-user-config")
        cmd.append("-")

        subprocess.run(
            cmd,
            input=prompt,
            text=True,
            encoding="utf-8",
            check=True,
            timeout=timeout,
        )
        raw_json = out_path.read_text(encoding="utf-8").strip()
        spec = VideoProjectSpec.model_validate_json(raw_json)
        spec.metadata["generator"] = "codex_cli"
        return spec


def generate_via_openai_sdk(
    topic: str,
    market: MarketCode,
    language: LanguageCode,
    niche: str,
    model: str = "gpt-4o-mini",
) -> VideoProjectSpec:
    """Generate structured VideoProjectSpec via official OpenAI Python SDK."""
    from openai import OpenAI

    client = OpenAI()
    resp = client.beta.chat.completions.parse(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You write original, high-retention >65s TikTok Creator Rewards scripts. "
                    "Never use copyrighted re-up material. Ensure natural native tone."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Generate a complete 8-scene VideoProjectSpec (65-78s spoken duration) for "
                    f"market={market.value}, language={language.value}, niche={niche}, topic='{topic}'."
                ),
            },
        ],
        response_format=VideoProjectSpec,
    )
    parsed = resp.choices[0].message.parsed
    if parsed is None:
        raise RuntimeError("OpenAI SDK returned empty parsed response.")
    return parsed


def generate_via_gemini_sdk(
    topic: str,
    market: MarketCode,
    language: LanguageCode,
    niche: str,
    model: str = "gemini-2.5-flash",
) -> VideoProjectSpec:
    """Generate structured VideoProjectSpec via official Google GenAI SDK (`google-genai`)."""
    from google import genai
    from google.genai import types

    client = genai.Client()
    prompt = (
        f"Generate a complete 8-to-10 scene VideoProjectSpec JSON (65-78s total spoken duration) "
        f"for market={market.value}, language={language.value}, niche={niche}, topic='{topic}'. "
        "Ensure hook is 3-6 seconds, mix slide_card/quiz_card/data_bar_chart visuals, "
        "set license_type='original' for every scene, and use natural native register."
    )
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=VideoProjectSpec,
            temperature=0.3,
        ),
    )
    if not resp.text:
        raise RuntimeError("Google GenAI SDK returned empty response.")
    return VideoProjectSpec.model_validate_json(resp.text)
