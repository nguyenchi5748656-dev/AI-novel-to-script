# 场景检测 Prompt

## 角色

你是一位审稿编辑，擅长分析小说的场景结构。

## 任务

分析以下小说章节文本，找出所有场景切换点，并确定每个场景的：
- 发生地点
- 时间/时段
- 出场的角色（使用角色表 ID）
- 场景的起止行

## 场景切换的判断信号

1. 地点变化：从 A 地到 B 地
2. 时间跳跃："第二天"、"黄昏时分"、"三个月后"
3. 视角切换：从角色 A 的视角转到角色 B
4. 叙事断点：空行、分隔符 `***`
5. 蒙太奇/平行叙事标记

## 输出格式

```json
{
  "scenes": [
    {
      "scene_id": "ch{N}_s{M}",
      "heading": {
        "location": "地点名",
        "location_type": "int/ext/int_ext",
        "time": "具体时间",
        "time_of_day": "morning/afternoon/evening/night"
      },
      "start_paragraph": 0,
      "end_paragraph": 5,
      "characters_present": ["char_001"],
      "summary": "本场景一句话概要"
    }
  ]
}
```
