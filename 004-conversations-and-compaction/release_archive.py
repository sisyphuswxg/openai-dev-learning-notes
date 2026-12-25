"""在本地构造 50 轮虚构的日记 App 发版讨论，供压缩实验回放。"""

# 每项包括功能、操作和应当看到的结果。
FEATURES = (
    ("草稿自动保存", "写入一段文字并离开编辑页", "回到编辑页时能继续编辑最后一次保存的文字"),
    ("插入照片", "从相册选两张照片并调整顺序", "预览页只出现两张照片且顺序与编辑页一致"),
    ("日记全文搜索", "搜索只出现在正文里的短语", "搜索结果包含对应日记，点开后能定位到原文"),
    ("标签管理", "给两篇日记添加同一个标签", "标签页只列出这两篇日记，数量和标题都正确"),
    ("离线编辑", "断网修改一篇已有日记并保存", "恢复连接以后只同步一次，本地修改没有丢失"),
    ("导出日记", "把选中的日记导出为文档", "文档能打开，日期、标题和正文都与选中内容一致"),
)

DEVICES = ("小屏手机", "大屏手机", "平板竖屏", "平板横屏")
LIBRARIES = ("新建日记库", "从旧版迁移的日记库")
CHECKS = (
    "按默认设置操作，记录正常流程",
    "切换到深色模式，检查按钮和提示是否可读",
    "把系统字体调到最大，检查关键信息是否被遮挡",
    "操作中切到后台再返回，检查未完成的操作能否继续",
    "锁屏后解锁，检查是否回到正确的页面",
    "连续执行两次，检查列表是否出现意外的重复项",
    "在确认前取消，再重新操作，检查上一次的临时状态是否残留",
    "打开另一篇日记再返回，核对当前操作的对象",
    "完成后重启应用，核对界面显示和保存的数据",
    "回到默认设置，使用另一组数据重复验证",
)


def archived_turns() -> list[tuple[str, str]]:
    """
    每个元组依次是用户的问题和预先写好的助手回答，不会调用模型。
    """
    turns = [
        ("日记 App 的发布代号是 MAPLE-72。只回复收到。", "收到"),
        ("最终决定周五发布，发布前还要复查登录。只回复收到。", "收到"),
    ]
    for feature, action, expected in FEATURES:
        for device in DEVICES:
            for library in LIBRARIES:
                # 6 x 4 x 2 = 48
                question = f"请列出在{device}上使用{library}时，如何验证「{feature}」。"
                cases = []
                for number, check in enumerate(CHECKS, start=1):
                    # 48 x 10 = 480
                    case_id = f"QA-{len(turns) - 1:02d}-{number:02d}"
                    cases.append(
                        f"{case_id} {feature}。在{device}上准备{library}，用编号为 {case_id} 的日记做测试。"
                        f"操作时{action}。本项重点是{check}。"
                        f"验收时确认{expected}。如果结果不一致，记录出现差异的步骤和截图。"
                    )
                turns.append((question, "\n".join(cases)))
    return turns


def archive_messages(*, reports: bool) -> list[dict]:
    """
    archive和reports: 使用相同的问答材料。reports 模拟从测试库取回正文，程序不连接真实测试库。

    → 在本地离线生成一份 50 轮的模拟发版讨论历史，供压缩实验直接回放，避免真的让模型一轮轮聊 50 次（既慢又消耗大量生成费用）
    这50轮包括：
    1). 前 2 轮：确定发版计划（MAPLE-72、周五发布、发布前复查登录）
    2). 后 48 轮：由 6 个功能 × 4 种设备 × 2 种日记库组合而成，每轮 10 条用例，一共 480 条测试用例（总长度约 5 万 Token）

    params:
      report: 切换这480条用例的存放结构
      =false: （纯消息结构）：480 条用例全部写在助手 message 的正文中，返回 100 条消息：50 问 + 50 答。
          → 对应的是50轮（48轮中循环CHECKS，生成10条用例，用了.join(cases)合为一段完整文本，作为这一轮的1条assistant回复）
      =true:
    """
    messages = []
    for index, (question, answer) in enumerate(archived_turns()):
        messages.append({"role": "user", "content": question})
        if reports and index >= 2:
            # 模拟一次查询及对应的返回记录。发版决定始终放在最初两轮消息里。
            # 对于report，模拟的是“工具调用查测试库，function_call、function_call_output”，4条记录：
            #   1. message（user）：用户问怎么验证某功能
            #   2. function_call：模拟模型发起查询 get_test_cases({"batch": ...})
            #   3. function_call_output：把那 10 条长用例正文挪到这里（模拟外部程序查库后返回的结果）
            #   4. message（assistant）：模型只回复短短一句 "已从测试库取回本组的 10 条用例，尚未执行。"
            # 前 2 轮发版计划保持不变，后面 48 轮按上面这样改造后，列表总条数变成 2×2 + 48×4 = 196 条（加上第 51 轮确认共 198 条）
            # 但普通对话 message 依然是 102 条，只是把近 5 万 Token 的长文本从 assistant 消息搬进了 function_call_output 里
            # 102 = 4 + 96 + 2 (在load_archive中补上的)
            call_id = f"call_qa_{index - 1}"
            messages.extend([
                {
                    "type": "function_call",
                    "call_id": call_id,
                    "name": "get_test_cases",
                    "arguments": f'{{"batch": {index - 1}}}',
                },
                {"type": "function_call_output", "call_id": call_id, "output": answer},
            ])
            answer = "已从测试库取回本组的 10 条用例，尚未执行。"
        # 把历史回答明确标为输出文本，避免压缩后被当作 input_text 回放。
        messages.append(
            {
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": answer, "annotations": []}],
            }
        )
    return messages
