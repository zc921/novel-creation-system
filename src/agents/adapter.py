import time
from typing import Any

from src.agents.base import BaseAgent
from src.config.prompts import ADAPTER_SYSTEM_PROMPT, ADAPTER_USER_TEMPLATE
from src.models.schemas import AgentOutput


class AdapterAgent(BaseAgent):
    agent_id = "adapter"
    agent_name = "改编Agent"

    FORMAT_CONFIGS = {
        "tv_drama": {"format_type": "电视剧剧本", "episode_duration": 45, "scene_granularity": "精细"},
        "web_drama": {"format_type": "网剧剧本", "episode_duration": 30, "scene_granularity": "精细"},
        "short_drama": {"format_type": "短剧剧本", "episode_duration": 3, "scene_granularity": "粗略"},
    }

    SCRIPT_FALLBACK = {"scene_list": [], "timeline": {}, "character_adaptation": {}, "scene_adaptation": {}}

    async def execute(self, context: dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()

        try:
            approved_chapter = context.get("approved_content", "")
            character_setting = context.get("character_setting", {})
            scene_setting = context.get("scene_setting", {})
            script_format = context.get("script_format", "web_drama")

            format_config = self.FORMAT_CONFIGS.get(script_format, self.FORMAT_CONFIGS["web_drama"])

            user_prompt = ADAPTER_USER_TEMPLATE.format(
                approved_chapter=approved_chapter[:6000],
                character_setting=self._format_setting(character_setting)[:2000],
                scene_setting=self._format_setting(scene_setting)[:1000],
                format_type=format_config["format_type"],
                episode_duration=format_config["episode_duration"],
                scene_granularity=format_config["scene_granularity"],
            )

            self.logger.info("adapter_start", format=script_format)

            raw_response = await self._call_llm(
                system_prompt=ADAPTER_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.7,
                max_tokens=8192,
            )

            script_data = self._parse_json_response(raw_response, self.SCRIPT_FALLBACK)

            script_metadata = self._calculate_script_metadata(script_data)

            self.logger.info("adapter_complete", scene_count=script_metadata.get("total_scenes", 0))

            return self._build_output(
                status="success",
                data={
                    "script": script_data,
                    "metadata": script_metadata,
                },
                start_time=start_time,
            )

        except Exception as e:
            self.logger.error("adapter_failed", error=str(e))
            return self._build_error_output(str(e), start_time)

    def _calculate_script_metadata(self, script_data: dict[str, Any]) -> dict[str, Any]:
        scene_list = script_data.get("scene_list", [])
        characters: dict[str, int] = {}
        total_dialogue_lines = 0

        for scene in scene_list:
            for char in scene.get("characters", []):
                characters[char] = characters.get(char, 0) + 1
            total_dialogue_lines += len(scene.get("dialogue", []))

        return {
            "total_scenes": len(scene_list),
            "estimated_duration": len(scene_list) * 2,
            "character_appearances": characters,
            "total_dialogue_lines": total_dialogue_lines,
        }
