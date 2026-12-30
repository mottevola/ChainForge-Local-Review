"""Install the Simplified Chinese interface for the pinned ChainForge build."""
from hashlib import sha256
from importlib.metadata import distribution
import json
from pathlib import Path
import re

LABELS = {
    "Add Node +": "添加节点 +", "New Flow": "新建流程", "Example Flows": "示例流程",
    "Import": "导入", "Export": "导出", "Save": "保存", "Settings": "设置",
    "ChainForge Settings": "ChainForge 设置", "Saved Flows": "已保存的流程",
    "No saved flows found": "暂无已保存的流程", "Rename flow": "重命名流程",
    "Duplicate this flow": "复制此流程", "Delete this flow": "删除此流程",
    "Create a new flow": "创建新流程", "Export flow": "导出流程",
    "Export flow (.cforge)": "导出流程（.cforge）", "Export as YAML (.yml)": "导出为 YAML（.yml）",
    "Export data to Excel": "导出数据到 Excel", "Click to view all prompts": "查看所有提示词",
    "Basic Examples": "基础示例", "RAG Examples": "RAG 示例", "From docs": "文档示例",
    "API Keys": "API 密钥", "Custom Providers": "自定义提供方", "Advanced": "高级",
    "Ollama Settings": "Ollama 设置", "Remember my keys on this device": "在此设备上记住密钥",
    "Forget my keys": "清除已记住的密钥", "Send us feedback": "发送反馈", "GitHub Project": "GitHub 项目",
    "Cancel": "取消", "Close": "关闭", "Clear": "清空", "Delete": "删除",
    "Search": "搜索", "Find": "查找", "Edit name": "编辑名称", "Add +": "添加 +",
    "Tabular Data Node": "表格数据", "Text Fields Node": "文本字段", "Items Node": "项目列表",
    "Prompt Node": "提示词节点", "Chat Turn": "对话轮次", "Chat Turn Node": "对话节点",
    "Comment Node": "备注节点", "Inspect Node": "回答检查", "Vis Node": "结果可视化",
    "Simple Evaluator": "简单评分器", "JavaScript Evaluator": "JavaScript 评分器",
    "Python Evaluator": "Python 评分器", "JavaScript Processor": "JavaScript 处理器",
    "Python Processor": "Python 处理器", "Join Node": "合并节点", "Split Node": "拆分节点",
    "Filter Variables Node": "筛选变量", "Retrieval Node": "检索节点", "Chunking Node": "分块节点",
    "Rerank Node": "重排节点", "Documents Node": "文档节点", "Media Node": "媒体节点",
    "Import data": "导入数据", "Export data": "导出数据", "+ Add row": "+ 添加行",
    "Add Column": "添加列", "Rename column": "重命名列", "New column name": "新列名",
    "Load into": "加载到", "Sample": "抽样", "Toggle Random Sampling": "切换随机抽样",
    "+ add variant": "+ 添加变体", "Add prompt variant": "添加提示词变体",
    "Delete node": "删除节点", "Run evaluator over inputs": "对输入运行评分",
    "Run all evaluators over inputs": "运行全部评分器", "Save and Run": "保存并运行",
    "Return true if": "满足以下条件时判为通过", "Use a variable": "使用变量",
    "Clear variable": "清除变量", "Bar Chart": "条形图", "Box & Whiskers": "箱线图",
    "y-axis:": "纵轴：", "x-axis:": "横轴：", "group by:": "分组依据：",
    "LLM (default)": "模型（默认）", "Pick param to plot": "选择绘图参数",
    "Connect this node to responses to plot first.": "请先连接要绘制的回答。",
    "Group responses by": "回答分组依据", "Group by (in order):": "分组顺序：",
    "Select grouping variables": "选择分组变量", "Search responses": "搜索回答",
    "No responses to show.": "暂无可显示的回答。", "Only show scores": "仅显示分数",
    "Open fullscreen inspector": "全屏查看回答", "Open larger view": "放大查看",
    "Select all": "全选", "Deselect all": "取消全选", "fit view": "适应视图",
    "zoom in": "放大", "zoom out": "缩小", "toggle interactivity": "锁定或解锁画布",
    "Generate a list of...": "生成列表内容",
    "Items to generate": "生成条数", "Items to add": "新增条数",
    "Make outputs unconventional": "增加内容多样性", "Generate": "生成",
    "Extend": "扩充", "Replace": "替换", "Replace All": "全部替换",
    "Generate data for...": "描述要生成的数据", "Generate a column for...": "描述新增列",
    "Rows to generate": "生成行数", "Rows to add": "新增行数",
    "Questions to write": "问题数量", "Write Questions": "生成问题",
    "Write prompt variants": "生成提示词变体", "Prompt variants": "提示词变体",
    "How should they differ? (optional)": "希望怎样改写（选填）",
    "What kind of questions? (optional)": "问题类型（选填）",
    "AI Support Features": "AI 辅助功能", "Generate Code": "生成代码",
    "Edit Code": "修改代码", "Describe what to grade:": "描述评分标准",
    "Describe how to edit existing code:": "描述代码修改要求",
    "Undo AI code change": "撤销 AI 代码修改", "Submit": "确认",
    "Fast model": "快速模型", "Smart model": "分析模型",
    "AI features need setting up": "请启动本地 Qwen3 4B",
    "Failed to generate. Please try again.": "生成失败，请检查本地模型服务后重试。",
    "Failed to edit. Please try again.": "修改失败，请重试。",

    "Generate a list": "生成列表", "Generate table": "生成表格",
    "Add Variants": "添加变体", "Variants to add": "新增变体数",
    "Add new criteria:": "添加评价标准", "Define Evaluation Criteria": "定义评价标准",
    "Describe a new criterion to add, then press Enter:": "输入新增标准后按回车",
    "Generate with EvalGen": "生成评价规则",
    "Or describe a plot": "描述希望生成的图表",
    "Please enter a description": "请输入生成要求",
    "Undo replace": "撤销替换", "Undo replacing the table": "撤销表格替换",

}


def js(value):
    return json.dumps(value, ensure_ascii=False)


def localize(source):
    # Edit UI properties and leave data keys, enum values, and model outputs intact.
    pattern = r'(\b(?:children|label|placeholder|title|tooltip|runButtonTooltip|ariaLabel):)"([^"\\]*)"'
    source = re.sub(pattern, lambda m: (
        m[1] + js(LABELS[m[2]]) if m[2] in LABELS else m[0]
    ), source)
    for old, new in {
        'children:[" ","New Flow"," "]': 'children:[" 新建流程 "]',
        'children:[" ","Example Flows"," "]': 'children:[" 示例流程 "]',
        'children:null!==i&&void 0!==i?i:"Add +"': 'children:null!==i&&void 0!==i?i:"添加 +"',
        r'children:[n||"Response Providers",': 'children:[n||"模型提供方",',
        r'"Inspect responses\xa0"': r'"查看回答\xa0"',
        r'"Num responses per prompt:\xa0"': r'"每条提示词生成的回答数：\xa0"',
        r'children:"\xa0\xa0\xa0\xa0\xa0\xa0\xa0the value"': 'children:"以下内容"',
        'text:"% percent true"': 'text:"通过率（%）"',
        '?"Chat Turn":"Prompt Node"': '?"对话轮次":"提示词节点"',
        '||"Tabular Data Node"': '||"表格数据"',
        '||"Simple Evaluator"': '||"简单评分器"',
        '||"Inspect Node"': '||"回答检查"',
        '||"Vis Node"': '||"结果可视化"',
    }.items():
        source = source.replace(old, new)
    for array, labels in {
        "qI": ["回答原文", "转为小写后的回答"],
        "GI": ["包含", "开头是", "结尾是", "等于", "出现于"],
    }.items():
        original = f"data:{array},defaultValue:"
        if source.count(original) != 1:
            raise RuntimeError(f"Unexpected evaluator layout for {array}")
        source = source.replace(
            original, f"data:{array}.map((value,index)=>({{value,label:{js(labels)}[index]}})),defaultValue:"
        )
    menu_end = 'finally{i.f()}return r}),[m,L,w,g]);'
    if source.count(menu_end) != 1:
        raise RuntimeError("Unexpected provider menu structure")
    source = source.replace(menu_end, 'finally{i.f()}var locals=r.filter(x=>x.title.endsWith("（本地）"));r=r.filter(x=>!x.title.endsWith("（本地）")&&!x.title.includes("硅基流动")&&x.key!=="__custom/本地模型");if(locals.length)r.push({key:"local-models",title:"💻 本地模型",items:locals});return r}),[m,L,w,g]);')
    cache_export='93659:function(e,t,n){"use strict";n.d(t,{SF:function(){return N},mL:function(){return L},ZP:function(){return R}});'
    if source.count(cache_export)!=1:
        raise RuntimeError("Unexpected cache export")
    source=source.replace(cache_export,cache_export.replace('return R','return window.__cfReviewCache=R'))
    marker='classNames:"prompt-node",nodeId:b,contextMenuExts:on,children:['
    if source.count(marker)!=1:
        raise RuntimeError("Unexpected prompt node structure")
    button='(0,p.jsx)("button",{className:"nodrag",style:{margin:"8px",padding:"6px 12px",color:"#087e8b"},onClick:function(){window.dispatchEvent(new CustomEvent("chainforge-review",{detail:{nodeId:b,template:G,cache:window.__cfReviewCache.getAllMatching(function(){return true}),batch:window.__cfReviewCache.get(b+".json"),strings:window.__cfReviewCache.get("__s")||[]}}))},children:"智能审查"}),'
    source=source.replace(marker,marker+button)
    ai_hook='var r=(0,o.qI)(n.aiProvider,a),i=null!==r&&void 0!==r?r:(0,o.PW)(e,t,a),s=n.aiModels;'
    if source.count(ai_hook)!=1:
        raise RuntimeError("Unexpected AI helper routing")
    source=source.replace(ai_hook,'var r=(0,o.qI)("Ollama",a),i=r,s={Ollama:{fast:"qwen3:4b-instruct",smart:"qwen3:4b-instruct"}};i=Object.assign({},i,{settings:Object.assign({},i.settings,{ollama_url:window.location.origin+"/local-ai/api",temperature:0,num_predict:2400})});')
    source=source.replace('children:["Generative AI (",g.name,")"]','children:["生成式 AI（本地 Qwen3 4B）"]')
    # Older flows can store just the provider name, with the model in settings.
    # Preserve the full model ID when a flow stores it in the provider path.
    original = 'f=c.substring(0,c.indexOf("/")),d=c.length===f.length-1?void 0:c.substring(c.lastIndexOf("/")+1)'
    if source.count(original) != 1:
        raise RuntimeError("Unexpected custom provider routing code")
    return source.replace(
        original,
        'f=c.includes("/")?c.slice(0,c.indexOf("/")):c,d=c.includes("/")?c.slice(c.indexOf("/")+1)||void 0:void 0',
    )


def main():
    package = distribution("chainforge")
    if package.version != "0.3.7.4":
        raise RuntimeError(f"Unsupported ChainForge version: {package.version}")
    build = Path(package.locate_file("chainforge/react-server/build"))
    index = build / "index.html"
    html = index.read_text(encoding="utf-8")
    match = re.search(r'/static/js/(main\.[0-9a-f]+)(?:\.zh-[0-9a-f]+)?\.js', html)
    if match is None:
        raise RuntimeError("Could not find the ChainForge entry script")
    original = build / "static" / "js" / (match[1] + ".js")
    localized = localize(original.read_text(encoding="utf-8")).encode("utf-8")
    fingerprint = sha256(localized).hexdigest()[:12]
    filename = f"{match[1]}.zh-{fingerprint}.js"
    original.with_name(filename).write_bytes(localized)
    html = html.replace(match[0], f"/static/js/{filename}")
    # This ChainForge release inserts its bootstrap script at character 60.
    # Place the end of the charset element before that insertion point.
    prefix = '<!doctype html><html lang=zh-CN><head><meta charset=utf-8>'
    html = re.sub(r'^<!doctype html><html lang=[^>]+><head><meta charset=[^>]+> *', prefix.ljust(60), html, count=1)
    if '/static/js/inline-review.js' not in html:
        html=html.replace('</body>','<script src="/static/js/inline-review.js"></script></body>')
    (build/'static'/'js'/'inline-review.js').write_text((Path(__file__).parent/'inline-review.js').read_text(encoding='utf-8'),encoding='utf-8')
    html = html.replace('A visual programming environment for prompt engineering', '用于提示词工程和大模型评估的可视化工具')
    html = html.replace('You need to enable JavaScript to run this app.', '请启用 JavaScript 以使用 ChainForge。')
    if html != index.read_text(encoding="utf-8"):
        index.write_text(html, encoding="utf-8")
    print(f"ChainForge zh-CN: {filename}")


if __name__ == "__main__":
    main()
