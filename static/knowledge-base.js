/**
 * 信任天平 V3 — ToC 自我教育知识库
 * 浏览器全局变量: knowledgeBase
 * 由 build_kb.py 自动生成，编码: UTF-8
 */

var knowledgeBase = (function() {

  var biasEncyclopedia = {
  "algorithm_aversion": {
    "id": "algorithm_aversion",
    "title": "算法厌恶",
    "tagline": "在压力下过度相信「直觉」，而非数据驱动的判断",
    "body": "算法厌恶（Algorithm Aversion）是指人们在看到算法或 AI 犯错后，倾向于完全否定其价值——即使数据显示 AI 的整体表现优于或等于人类。这种偏误的根源在于人类对「完美」的非理性期待：我们允许人类专家犯错（「他也是人嘛」），却对机器的每一次失误印象极深。\n\n研究发现，当人们看到算法在少量案例中犯错后，对算法的信任会断崖式下降，而同样看到人类犯错后，信任只会缓慢降低。这种「双标」在高压情境下尤其明显——比如极端天气预警、投资决策、军事判断——人们更愿意相信「亲眼所见」或「几十年经验」，而非传感器融合数据或量化模型。\n\n这种偏误在管理学中的后果是：组织可能在明明适合引入 AI 的环节（如客观预测、批量筛选）仍坚持人工决策，造成效率损失和决策质量下降。",
    "examples": ["在极端天气预警中，资深气象员凭「看云」经验否定卫星数据分析，结果暴雨如期而至（S01）。", "在股票投资决策中，金牌分析师因 CEO 的表面自信而推翻量化模型的下跌预测（S02）。", "在税务异常预警中，老税务员因个人信任关系否定 AI 的模式异常分析（S57）。"],
    "research": "Dietvorst, Simmons, & Massey (2015) 在《Journal of Experimental Psychology: General》上首次系统描述了算法厌恶现象，发现即使算法准确率显著高于人类，人们仍倾向于选择人类判断。后续研究进一步发现，给用户有限的算法调整权可以显著缓解算法厌恶。"
  },
  "expert_halo": {
    "id": "expert_halo",
    "title": "专家光环",
    "tagline": "过度信任「资深人士」的身份标签，而非审视其分析依据",
    "body": "专家光环（Expert Halo / Authority Bias）是指当决策者面对「资深专家」或「老手」的身份标签时，自动赋予其更高的可信度——即使专家的判断依据并不比 AI 更可靠。这是一种基于身份而非内容的信任。\n\n这种偏误的危险在于：专家在其长期经验中形成的直觉，往往是「快思考」（系统 1）的产物，而非系统性的数据分析。在复杂系统（如金融市场、电力调度、供应链管理）中，直觉的可靠性远不如结构化模型。但「XX年经验」「金牌XX」的标签会触发我们从小被社会化的「尊重权威」心理。\n\n在信任天平实验中，许多被试宁可相信「老消防员对城东新商圈的主观判断」，也不信基于五年火警热力图的空间规划 AI（S26）——这正是专家光环的经典表现。",
    "examples": ["在房屋抵押贷款审批中，客户经理因「老客户介绍」的人脉信息否决风控模型（S10）。", "在城市消防站选址中，老消防员的「一线直觉」碾压了火警热力图的客观数据（S26）。", "在食品添加剂风险评估中，老工程师的「天然=安全」观念战胜了现代毒理学模型（S74）。"],
    "research": "Milgram (1963) 的权威服从实验是专家光环偏误的早期经典研究。在 AI 时代，Logg, Minson, & Moore (2019) 发现人们更倾向于相信算法建议而非人类建议，但这恰好与专家光环形成张力——当「人类专家」标签被强调时，权威偏误会重新占据主导。"
  },
  "individual_difference": {
    "id": "individual_difference",
    "title": "个体差异偏见",
    "tagline": "认为「我的情况是特殊的」，拒绝适用于大多数人的规律",
    "body": "个体差异偏见（Individual Difference Bias）是一个伞式概念，包含三个密切相关的子偏误：独特性忽视——拒绝承认统计数据对自己适用；个性化偏差——过度看重人的「不可量化特质」（如潜力、逆商、灵气）；独特性寻求——在情感类决策中刻意回避标准化方案，追求「人味」。\n\n这三者的共同内核是：决策者高估了个体案例的特殊性，低估了大样本统计规律的普遍适用性。例如，在罕见病诊断中，患者坚信「我的身体是独特的，机器不懂我」（S03），即使 AI 对比了全球 500 万份同类基因样本。在运动员选材中，教练认为「意志力不可数字化」而否定生物力学模型（S19）。\n\n在管理实践中，个体差异偏见表现为：面试官被候选人的「谈吐灵气」打动而忽略结构化评估数据、HR 认为「每个人的潜力都是独特的」而拒绝绩效预测模型、管理者用「我们的公司文化不一样」来抵制经过验证的管理实践。",
    "examples": ["在罕见病精准医疗中，患者认为「我的身体是独特的，机器不懂我」，否认 500 万份样本的比对结果（S03）。", "在青少年运动员选材中，教练坚信「意志力不可数字化」，排斥生物力学模型（S19）。", "在婚恋匹配中，用户期待「浪漫火花」，否定结构化匹配的理性基础（S36）。"],
    "research": "Harris (2020) 在《The Art of Statistics》中详细讨论了「独特性幻觉」：人类大脑演化出快速识别「与众不同」的倾向，这在狩猎采集时代有利于生存，但在现代社会容易导致对统计规律的抗拒。Kahneman 的系统 1/系统 2 框架也为理解此偏误提供了理论基础。"
  },
  "algorithm_appreciation": {
    "id": "algorithm_appreciation",
    "title": "算法欣赏",
    "tagline": "对「大数据」和「算法」的盲目崇拜，忽视其适用边界",
    "body": "算法欣赏（Algorithm Appreciation）与算法厌恶恰好相反：它是指人们在面对「AI」「大数据」「模型预测」等词汇时，不假思索地赋予其更高可信度——即使在该领域 AI 的能力并不比人类强（甚至更差）。\n\n这种偏误在低能力+低个性化（Q3）和低能力+高个性化（Q4）象限中尤为常见——恰恰是在 AI 最不擅长的领域，用户反而容易被「算法」话术说服。例如，在新口味奶茶研发中，研发机器人的「分析了 3000 种成分组合」听起来比店长的「白桃乌龙稳妥」更科学——但其实双方新品存活率都是 50%（S06）。\n\n算法欣赏在管理中的危险在于：它可能引导组织在 AI 不擅长甚至有害的领域（如道德伦理判断、创意评估、情感支持）过度引入自动化，造成「用数据伦理」或「用算法管理人情」的偏差。",
    "examples": ["在爆款短视频预测中，用户因「12 个火爆元素拆解」而崇拜流量模型，其实双方准确率都不高（S05）。", "在假释审核中，用户错误地在道德伦理问题上寻求「客观数据」，而忽视个体悔意（S07）。", "在新闻标题生成中，用户被「数据驱动标题」的诱惑吸引，忽视媒体伦理（S45）。"],
    "research": "Logg, Minson, & Moore (2019) 在《Organizational Behavior and Human Decision Processes》上提出了算法欣赏的概念，发现人们在预测任务中更倾向于接受算法建议而非人类判断。但这种偏好是情境依赖的：在道德和主观判断任务中，算法欣赏可能导致严重后果。"
  },
  "automation_dependency": {
    "id": "automation_dependency",
    "title": "自动化依赖",
    "tagline": "误以为算法能通过组合优化得出「最优解」，忽视人文判断",
    "body": "自动化依赖（Automation Dependency / Automation Bias）是指决策者过度信任自动化系统的输出，即使面对矛盾信息也倾向于服从——甚至放弃自己的独立判断。与算法欣赏不同，自动化依赖更侧重「追随系统建议而不加批判」，而非仅仅是「觉得 AI 更厉害」。\n\n典型表现是：当自动化系统给出一个看似精确的数字或方案时（「模型显示此方案最优」「效率提升 40%」），用户会停止追问「这个模型在什么假设下成立？」「数据本身有没有偏差？」「有没有模型无法量化的因素？」。在办公室布局设计中，AI 推荐「全开放+大量绿植+睡眠舱」，听起来像是基于 500 家公司数据的最优解——但它忽略了空间设计中的文化差异和个人偏好（S14）。\n\n自动化依赖在管理场景中的高风险案例包括：在心理咨询聊天机器人的引入决策中，管理者被「效果与人类咨询师无显著差异」和「成本降低 80%」的数据说服，而忽视了初次接诊中建立情感信任这种不可替代的人类价值（S54）。",
    "examples": ["在办公室布局设计中，用户相信算法能通过全球 500 家公司数据组合出「最优解」，忽略人文关怀（S14）。", "在心理咨询机器人部署中，管理者被「效果相同、成本大降」说服，忽视情感信任建立（S54）。", "在物流最后一公里机器人投放中，用户崇拜效率数据，忽视老旧小区的现实障碍（S38）。"],
    "research": "Parasuraman & Riley (1997) 在《Human Factors》上首次系统定义了自动化偏见。随着 AI 系统在各行业普及，这一概念已扩展为更广义的自动化依赖——不仅是对机器输出的不质疑，更是对「量化指标」本身的盲目信任，忽视了无法量化的因素。"
  }
};

  var aiProgress = {
  "medical": {
    "id": "medical",
    "sector": "医疗健康",
    "icon": "🏥",
    "capability": "在医学影像识别领域，AI 已在多个子任务上达到或超越人类专家水平：皮肤癌分类、糖尿病视网膜病变筛查、肺结节检测等方面的 AUC 均超过 0.95。在病理切片分析、基因组变异解读、药物分子发现等方向，AI 的吞吐量和一致性显著优于人类。\n\n在临床决策支持方面，IBM Watson Health 的探索虽然未达预期，但专科 AI（如 Sepsis Watch 用于败血症预警）在医院场景取得了实际成效。大型语言模型（如 GPT-4、Med-PaLM 2）在医疗执照考试中的得分已超过人类及格线。",
    "limitation": "然而，医疗 AI 面临严峻挑战：第一，泛化能力不足——在训练数据之外的人群或设备上表现下降（「分布外问题」）。第二，可解释性缺失——深度学习模型是黑箱，医生不愿信任一个「不知道为什么」的建议。第三，责任归属模糊——如果 AI 误诊，责任归医生还是算法开发者？第四，数据隐私和伦理问题——医疗数据是最敏感的个人信息。",
    "typicalApps": "皮肤癌影像识别 · 眼底病变筛查 · 药物靶点发现 · 败血症早期预警 · 病理切片辅助判读 · 电子病历信息提取",
    "trustNote": "在客观、标准化、数据充裕的医学任务上——AI 值得较高信任。但在涉及罕见病、个体化治疗、心理关怀的任务中——应保留人类医生的最终判断权。"
  },
  "judicial": {
    "id": "judicial",
    "sector": "司法与公共政策",
    "icon": "⚖️",
    "capability": "AI 在司法领域的典型应用是再犯风险评估工具（如美国的 COMPAS、PSA）。这些系统通过分析被告的年龄、犯罪史、就业状况等变量，输出再犯概率分数，用于辅助保释、假释和量刑决定。研究显示，这类工具在预测再犯率方面的准确率与人类法官相当（约 65-70%）。\n\n此外，AI 也在法律文书审查、合同条款分析、先例检索等方向大幅提升了效率。自然语言处理技术可以帮助律师在数小时内完成过去需要数周的文件查阅工作。某些司法管辖区已开始试用 AI 辅助小额诉讼的在线裁决。",
    "limitation": "司法 AI 的核心争议在于公平性与偏见。COMPAS 被 ProPublica 调查发现存在种族偏差：黑人被告被错误标记为高风险的概率是白人的两倍。即使算法设计者刻意排除了种族变量，其他变量（如邮政编码、就业状况）可能作为种族的代理变量，间接复制社会偏见。\n\n此外，「算法正义」面临一个根本冲突：统计公平的多种定义（人口均等、机会均等、个体公平）在数学上无法同时满足。这不仅是技术问题，更是价值观选择问题。",
    "typicalApps": "再犯风险评估 · 法律文书审查 · 合同条款分析 · 先例检索 · 小额诉讼辅助裁决 · 案件量预测",
    "trustNote": "在客观预测和法律检索任务上——AI 可大幅提升效率。但在涉及人身自由、家庭关系、道德判断的裁决中——AI 只应作为参考，人类法官保留最终决定权。"
  },
  "finance": {
    "id": "finance",
    "sector": "金融服务",
    "icon": "💰",
    "capability": "金融是 AI 应用最成熟的行业之一。在量化交易领域，算法驱动的交易量已占美股交易总量的60% 以上。在风险管控方面，信用评分模型、反欺诈检测系统、反洗钱（AML）筛查已深度嵌入银行核心业务流程。高频交易中的延迟已进入纳秒级竞争。\n\n近年来，大语言模型开始在金融客服、研报摘要生成、合规文档审查等领域崭露头角。BloombergGPT 等金融专用大模型在金融 NLP 任务上优于通用模型。保险行业中的 AI 核保和定价模型也在逐步替代传统的精算表格。",
    "limitation": "金融 AI 的风险同样突出：第一，模型过拟合——金融市场的规律不断变化，历史数据可能无法预测未来（尤其是黑天鹅事件）。第二，羊群效应放大——当多个机构使用相似的 AI 模型时，可能在市场波动中同步操作，加剧系统性风险（2010 年 Flash Crash 即为典型）。第三，可解释性与监管合规——银行被要求解释其信贷和风控决策，但深度学习模型难以提供简单清晰的解释。",
    "typicalApps": "信用评分 · 反欺诈检测 · 量化交易 · 保险核保定价 · 反洗钱筛查 · 金融文本分析",
    "trustNote": "在结构化数据充裕、规律相对稳定的金融任务（如反欺诈、信用评分）上——信任 AI 是合理的。但在涉及黑天鹅事件预测、宏观趋势判断的任务中——应保持谨慎。"
  },
  "education": {
    "id": "education",
    "sector": "教育培训",
    "icon": "📚",
    "capability": "教育 AI 主要集中在自适应学习和智能批改两个方向。Knewton、ALEKS 等自适应学习平台可以根据学生的知识薄弱点动态调整学习路径和题目难度，在数学和语言学习等结构化知识领域展现了良好的个性化效果。\n\n在作文自动批改方面，E-rater（ETS 开发）已在 GRE 和 TOEFL 写作评分中实际使用多年，其与人工评分的相关系数达到 0.8 以上。大语言模型的出现进一步提升了开放性问题评估和反馈生成的质量。在高校招生预测方面，基于历史数据的学术潜力模型在预测学生毕业率上表现出色。",
    "limitation": "教育 AI 的边界同样清晰：第一，它在测评「已知知识的掌握程度」上表现好，但在测评「创造力」「批判性思维」「协作能力」等核心素养方面能力有限——而这些恰恰是未来教育的重点。第二，评分模型可能存在文化和社会偏见——对非英语母语者、少数族裔学生的写作风格可能给出系统性低分。第三，过度依赖 AI 教学可能导致师生情感连接的弱化，而研究表明师生关系是学习效果的重要预测变量。",
    "typicalApps": "自适应学习路径 · 作文自动批改 · 学术潜力预测 · 学习行为分析 · 知识点薄弱诊断 · 课程推荐引擎",
    "trustNote": "在客观知识测评、结构化学习路径规划上——AI 可以信赖。但在评定学生综合素质、识别特殊天赋和潜力的任务中——教师的主观判断不可替代。"
  },
  "creative": {
    "id": "creative",
    "sector": "创意与媒体",
    "icon": "🎨",
    "capability": "生成式 AI 是创意领域近年来最具冲击力的技术变革。Midjourney、DALL-E、Stable Diffusion 在视觉创意上已达到专业水准（甚至获得艺术比赛奖项）；Suno、Udio 在音乐生成上可产出旋律流畅的歌曲；Sora 在视频生成上展示了物理世界模拟的初步能力。\n\n在内容推荐和趋势预测方面，TikTok 的推荐算法已被证明具有极强的用户偏好捕捉和爆款制造能力。Netflix 的个性化推荐每年为其节省约 10 亿美元的订阅流失。大语言模型在文案撰写、广告创意、标题生成等任务上的辅助能力已被广泛认可。",
    "limitation": "但创意 AI 的根本局限在于：它只能「重组」已有模式，无法「创造」全新的范式。AI 可以生成一万首披头士风格的歌曲，但它不能生成披头士——因为它无法经历那些塑造了披头士的文化时刻和情感体验。\n\n在预测「什么东西会火」这种高度依赖社会传播动力学的任务上，AI 的表现并不比人类更好（信任天平中双方准确率都在 40-50% 左右）。流行文化的引爆涉及社会网络效应、情感共鸣、时代精神等 AI 尚难建模的因素。",
    "typicalApps": "图像/视频生成 · 音乐/文案创作辅助 · 内容个性化推荐 · 广告素材优化 · 热点趋势预测 · 营销策略辅助",
    "trustNote": "在内容生产效率工具和推荐优化上——AI 是强大的助手。在判断「什么东西会火」「什么真正有原创性」时——保留人类创作者和编辑的判断，AI 只是参考。"
  },
  "hr": {
    "id": "hr",
    "sector": "人力资源",
    "icon": "👥",
    "capability": "HR 领域的 AI 应用主要集中在招聘筛选和员工留存预测。简历解析和候选人匹配算法可以将初筛效率提高数十倍——基于技能、经验、教育背景的结构化匹配已相当成熟。Pymetrics 等平台使用神经科学游戏来评估候选人的认知和性格特征，声称能减少面试偏见。\n\n在员工管理方面，离职风险预测模型可以利用考勤、绩效、沟通频率等内部数据，提前 3-6 个月识别高离职风险员工。大语言模型在面试问题生成、绩效评估总结草拟等辅助任务上也展现出实用性。",
    "limitation": "HR AI 的最大隐患是「偏见的自动化」：如果历史数据中存在性别或种族偏见（如男性更容易被提拔为高管），模型会学习和放大这些偏见。Amazon 曾在 2018 年废弃了一款内部招聘工具，因为它学会了将「女性」相关词汇（如「女子学院」）降权。\n\n此外，招聘中的很多关键维度（如领导潜力、团队文化契合度、逆境适应力）很难被量化，而过度依赖 AI 筛选可能导致「高分但无灵气」的候选人胜出——这正是信任天平中个性化偏差所揭示的问题。",
    "typicalApps": "简历智能筛选 · 候选人匹配评分 · 离职风险预测 · 面试问题生成 · 绩效总结辅助 · 薪酬基准分析",
    "trustNote": "在简历初筛和结构化匹配上——信任 AI 是高效的。在最终面试评估、文化契合判断、领导潜力识别上——人类的经验和直觉至关重要。"
  }
};

  var books = [
  {
    "id": 0,
    "title": "思考，快与慢",
    "titleEn": "Thinking, Fast and Slow",
    "author": "丹尼尔·卡尼曼（Daniel Kahneman）",
    "reason": "诺奖得主的毕生研究精华。系统 1（直觉快思考）与系统 2（理性慢思考）的框架，是理解所有偏误的基础——包括你为什么会在匿名比较时倾向某个分析路径，以及为什么来源标签会改变你的信任。",
    "url": "https://book.douban.com/subject/10785583/"
  },
  {
    "id": 1,
    "title": "算法霸权",
    "titleEn": "Weapons of Math Destruction",
    "author": "凯西·奥尼尔（Cathy O'Neil）",
    "reason": "华尔街量化分析师出身的数学家，深度揭露算法如何在美国教育、司法、信贷等领域加剧社会不公。如果你在信任天平中对「自动化依赖」得分较高，这本书会让你重新审视「数据中立」的迷思。",
    "url": "https://book.douban.com/subject/26998502/"
  },
  {
    "id": 2,
    "title": "人工智能简史",
    "titleEn": "A Brief History of Artificial Intelligence",
    "author": "尼克",
    "reason": "中文世界最好的 AI 科普之一。从图灵到达特茅斯会议，从专家系统到深度学习，用通俗语言讲述 AI 的发展逻辑。适合希望在测试后系统了解 AI 能力边界的读者。",
    "url": "https://book.douban.com/subject/27102257/"
  },
  {
    "id": 3,
    "title": "AI 3.0",
    "titleEn": "Artificial Intelligence: A Guide for Thinking Humans",
    "author": "梅拉妮·米歇尔（Melanie Mitchell）",
    "reason": "计算机科学家写的 AI 素养之书，不神话也不贬低，客观冷静地分析 AI 目前到底能做什么、不能做什么。特别适合「算法欣赏」得分高的读者——帮助你建立对 AI 能力的理性认知。",
    "url": "https://book.douban.com/subject/35469577/"
  },
  {
    "id": 4,
    "title": "噪声：人类判断的缺陷",
    "titleEn": "Noise: A Flaw in Human Judgment",
    "author": "丹尼尔·卡尼曼、奥利维耶·西博尼、卡斯·桑斯坦",
    "reason": "《思考，快与慢》的实践续篇。揭示了一个惊人的事实：同一案件在不同法官之间、甚至同一法官在不同日子，判决差异远远超出你的想象。数据驱动的判断不一定完美，但它的一致性恰好是人类的弱点。",
    "url": "https://book.douban.com/subject/35468959/"
  },
  {
    "id": 5,
    "title": "人类的终极问题",
    "titleEn": "",
    "author": "袁越（土摩托）",
    "reason": "从「我们是谁」「我们从哪里来」「我们要去哪里」三个终极问题出发，串联了生物学、考古学、人工智能的前沿发展。通俗好看，适合想从更宏大的视角理解「人类 vs AI」关系的读者。",
    "url": "https://book.douban.com/subject/34851570/"
  },
  {
    "id": 6,
    "title": "黑箱社会",
    "titleEn": "The Black Box Society",
    "author": "弗兰克·帕斯奎尔（Frank Pasquale）",
    "reason": "法学教授深度分析算法黑箱如何重塑金融、媒体、司法领域的权力结构。如果你关心「算法的决定影响了你的生活，但你却无法追问为什么」，这本书是必读。",
    "url": "https://book.douban.com/subject/26601246/"
  },
  {
    "id": 7,
    "title": "人情与面子：中国人的权力游戏",
    "titleEn": "",
    "author": "黄光国",
    "reason": "华人社会心理学经典。信任天平中很多偏误——如专家光环、个性化偏差——在中国文化背景下尤为突出。这本书帮助你理解「为什么我们对「关系」和「面子」如此敏感」，以及这种文化心理如何影响我们对 AI 的信任。",
    "url": "https://book.douban.com/subject/1050609/"
  },
  {
    "id": 8,
    "title": "超级预测",
    "titleEn": "Superforecasting: The Art and Science of Prediction",
    "author": "菲利普·泰洛克（Philip Tetlock）",
    "reason": "历时 20 年的大型预测研究项目，发现「超级预测者」——那些预测准确率远超专家和模型的普通人——的共同特质。对于想在「算法 vs 人类判断」之间找到最优组合的人来说，这本书提供了基于证据的实用框架。",
    "url": "https://book.douban.com/subject/26868871/"
  },
  {
    "id": 9,
    "title": "看不见的女性",
    "titleEn": "Invisible Women: Data Bias in a World Designed for Men",
    "author": "卡罗琳·克里亚多·佩雷斯（Caroline Criado Pérez）",
    "reason": "以大量数据和案例揭示了：当数据收集本身就存在性别盲区时，基于这些数据训练的 AI 会系统性地忽视和伤害女性。信任天平教你看清「算法偏误」，这本书让你看到「数据偏误」更隐蔽的根源。",
    "url": "https://book.douban.com/subject/35169354/"
  }
];

  var _biasToSectors = {
  "algorithm_aversion": ["medical", "finance", "judicial"],
  "expert_halo": ["finance", "hr", "education"],
  "individual_difference": ["medical", "education", "hr"],
  "algorithm_appreciation": ["creative", "judicial", "hr"],
  "automation_dependency": ["creative", "finance", "hr"]
};

  var _biasToBooks = {
  "algorithm_aversion": [0, 1, 8],
  "expert_halo": [4, 7, 0],
  "individual_difference": [0, 5, 8],
  "algorithm_appreciation": [3, 1, 6],
  "automation_dependency": [1, 3, 9]
};

  function matchCards(biasSignals, topBiases) {
    var sorted = Object.keys(biasSignals).sort(function(a, b) {
      return biasSignals[b] - biasSignals[a];
    }).slice(0, 2);
    var cards = [];
    for (var i = 0; i < sorted.length; i++) {
      var biasKey = sorted[i];
      var bias = biasEncyclopedia[biasKey];
      if (!bias) continue;
      cards.push({
        type: "bias", biasKey: biasKey,
        title: "🧠 " + bias.title,
        tagline: bias.tagline, body: bias.body,
        examples: bias.examples, priority: "primary"
      });
      var sectors = _biasToSectors[biasKey] || [];
      for (var j = 0; j < Math.min(sectors.length, 2); j++) {
        var sector = aiProgress[sectors[j]];
        if (!sector) continue;
        cards.push({
          type: "ai_progress", sectorKey: sectors[j],
          title: sector.icon + " AI 在" + sector.sector + "领域",
          body: sector.capability + "\n\n" + sector.limitation,
          trustNote: sector.trustNote, priority: "secondary"
        });
      }
      var bookIndices = _biasToBooks[biasKey] || [];
      for (var k = 0; k < Math.min(bookIndices.length, 2); k++) {
        var book = books[bookIndices[k]];
        if (!book) continue;
        cards.push({
          type: "book", bookId: bookIndices[k],
          title: "📖 " + book.title, author: book.author,
          body: book.reason, url: book.url, priority: "secondary"
        });
      }
    }
    return cards;
  }

  return {
    biasEncyclopedia: biasEncyclopedia,
    aiProgress: aiProgress,
    books: books,
    matchCards: matchCards,
    _biasToSectors: _biasToSectors,
    _biasToBooks: _biasToBooks
  };
})();