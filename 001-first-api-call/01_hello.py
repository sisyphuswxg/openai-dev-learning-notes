"""把一条开发记录改写成给用户看的更新说明。"""

from openai import OpenAI

client = OpenAI()  # 从环境变量 OPENAI_API_KEY 读取密钥

response = client.responses.create(
    model="gpt-5.4-mini",
    input="把这条开发记录改成一句给用户看的更新说明，只输出这句话。离线写日记，联网后会重复上传，已修复。",
)
print(response.output_text)
