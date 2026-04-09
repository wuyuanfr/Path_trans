"""
内置医学术语词典种子数据

涵盖病理学、临床医学、检验科等常用术语（EN ↔ ZH）。
首次启动时自动写入数据库，已存在则跳过。
"""
from backend.app.db.database import SessionLocal
from backend.app.db.models import TermEntry

# (source_term, target_term, domain, definition)
BUILTIN_TERMS_EN_ZH = [
    # ── 病理学 ──────────────────────────────────────────────────────────────
    ("adenocarcinoma", "腺癌", "pathology", "起源于腺体上皮的恶性肿瘤"),
    ("squamous cell carcinoma", "鳞状细胞癌", "pathology", "起源于鳞状上皮的恶性肿瘤"),
    ("carcinoma in situ", "原位癌", "pathology", "局限于上皮内的癌，尚未侵犯基底膜"),
    ("metastasis", "转移", "pathology", "恶性肿瘤扩散至远处部位"),
    ("biopsy", "活组织检查", "pathology", "取活体组织进行病理检查"),
    ("lymph node", "淋巴结", "pathology", ""),
    ("necrosis", "坏死", "pathology", "细胞或组织死亡"),
    ("fibrosis", "纤维化", "pathology", "组织内纤维结缔组织过度增生"),
    ("inflammation", "炎症", "pathology", ""),
    ("dysplasia", "发育不良", "pathology", "细胞形态异常但尚未达到癌变"),
    ("hyperplasia", "增生", "pathology", "细胞数量增多"),
    ("atrophy", "萎缩", "pathology", "器官或组织体积缩小"),
    ("edema", "水肿", "pathology", "组织间隙液体积聚"),
    ("hemorrhage", "出血", "pathology", ""),
    ("thrombus", "血栓", "pathology", "血管内血液凝固形成的固体团块"),
    ("embolism", "栓塞", "pathology", ""),
    ("infarction", "梗死", "pathology", "局部组织因血供中断而坏死"),
    ("granuloma", "肉芽肿", "pathology", "慢性炎症的特征性病变"),
    ("abscess", "脓肿", "pathology", "局部化脓性炎症伴组织溶解坏死"),
    ("calcification", "钙化", "pathology", "组织内钙盐沉积"),
    ("immunohistochemistry", "免疫组织化学", "pathology", "利用抗体检测组织中特定抗原的技术"),
    ("frozen section", "冰冻切片", "pathology", "术中快速病理诊断方法"),
    ("Ki-67", "Ki-67", "pathology", "细胞增殖标志物"),
    ("HER2", "人表皮生长因子受体2", "pathology", "乳腺癌预后标志物"),
    ("ER", "雌激素受体", "pathology", "乳腺癌激素受体"),
    ("PR", "孕激素受体", "pathology", "乳腺癌激素受体"),
    ("tumor grade", "肿瘤分级", "pathology", "根据细胞分化程度对肿瘤恶性程度的评估"),
    ("staging", "分期", "pathology", "根据肿瘤范围对疾病严重程度的评估"),
    ("margin", "切缘", "pathology", "手术切除标本的边缘"),
    ("lymphovascular invasion", "淋巴血管浸润", "pathology", ""),
    ("perineural invasion", "神经周围浸润", "pathology", ""),

    # ── 通用临床 ────────────────────────────────────────────────────────────
    ("diagnosis", "诊断", "medical", ""),
    ("prognosis", "预后", "medical", ""),
    ("treatment", "治疗", "medical", ""),
    ("surgery", "手术", "medical", ""),
    ("chemotherapy", "化学治疗", "medical", "化疗"),
    ("radiotherapy", "放射治疗", "medical", "放疗"),
    ("immunotherapy", "免疫治疗", "medical", ""),
    ("targeted therapy", "靶向治疗", "medical", ""),
    ("clinical trial", "临床试验", "medical", ""),
    ("informed consent", "知情同意", "medical", ""),
    ("adverse effect", "不良反应", "medical", ""),
    ("contraindication", "禁忌症", "medical", ""),
    ("comorbidity", "合并症", "medical", ""),
    ("recurrence", "复发", "medical", ""),
    ("remission", "缓解", "medical", ""),
    ("palliative care", "姑息治疗", "medical", ""),
    ("anesthesia", "麻醉", "medical", ""),
    ("resection", "切除术", "medical", ""),
    ("laparoscopy", "腹腔镜检查", "medical", ""),
    ("endoscopy", "内窥镜检查", "medical", ""),

    # ── 检验科 ──────────────────────────────────────────────────────────────
    ("complete blood count", "全血细胞计数", "lab", "CBC"),
    ("white blood cell", "白细胞", "lab", "WBC"),
    ("red blood cell", "红细胞", "lab", "RBC"),
    ("hemoglobin", "血红蛋白", "lab", "Hb"),
    ("platelet", "血小板", "lab", "PLT"),
    ("C-reactive protein", "C反应蛋白", "lab", "CRP"),
    ("erythrocyte sedimentation rate", "红细胞沉降率", "lab", "ESR，血沉"),
    ("blood glucose", "血糖", "lab", ""),
    ("creatinine", "肌酐", "lab", ""),
    ("ALT", "丙氨酸氨基转移酶", "lab", "谷丙转氨酶"),
    ("AST", "天冬氨酸氨基转移酶", "lab", "谷草转氨酶"),
    ("tumor marker", "肿瘤标志物", "lab", ""),
    ("CEA", "癌胚抗原", "lab", ""),
    ("AFP", "甲胎蛋白", "lab", ""),
    ("PSA", "前列腺特异性抗原", "lab", ""),
    ("CA125", "糖类抗原125", "lab", ""),
    ("CA19-9", "糖类抗原19-9", "lab", ""),

    # ── 放射科 ──────────────────────────────────────────────────────────────
    ("computed tomography", "计算机断层扫描", "radiology", "CT"),
    ("magnetic resonance imaging", "磁共振成像", "radiology", "MRI"),
    ("positron emission tomography", "正电子发射断层扫描", "radiology", "PET"),
    ("ultrasound", "超声检查", "radiology", ""),
    ("X-ray", "X线检查", "radiology", ""),
    ("contrast enhancement", "对比增强", "radiology", ""),
    ("lesion", "病变", "radiology", ""),
    ("nodule", "结节", "radiology", ""),
    ("mass", "肿块", "radiology", ""),
    ("cyst", "囊肿", "radiology", ""),
]

BUILTIN_TERMS_ZH_EN = [
    ("腺癌", "adenocarcinoma", "pathology", ""),
    ("鳞状细胞癌", "squamous cell carcinoma", "pathology", ""),
    ("原位癌", "carcinoma in situ", "pathology", ""),
    ("转移", "metastasis", "pathology", ""),
    ("活组织检查", "biopsy", "pathology", ""),
    ("淋巴结", "lymph node", "pathology", ""),
    ("坏死", "necrosis", "pathology", ""),
    ("纤维化", "fibrosis", "pathology", ""),
    ("炎症", "inflammation", "pathology", ""),
    ("发育不良", "dysplasia", "pathology", ""),
    ("诊断", "diagnosis", "medical", ""),
    ("预后", "prognosis", "medical", ""),
    ("化学治疗", "chemotherapy", "medical", ""),
    ("放射治疗", "radiotherapy", "medical", ""),
    ("免疫治疗", "immunotherapy", "medical", ""),
    ("靶向治疗", "targeted therapy", "medical", ""),
    ("全血细胞计数", "complete blood count", "lab", ""),
    ("白细胞", "white blood cell", "lab", ""),
    ("红细胞", "red blood cell", "lab", ""),
    ("血红蛋白", "hemoglobin", "lab", ""),
    ("C反应蛋白", "C-reactive protein", "lab", ""),
    ("肿瘤标志物", "tumor marker", "lab", ""),
    ("癌胚抗原", "carcinoembryonic antigen", "lab", "CEA"),
    ("计算机断层扫描", "computed tomography", "radiology", "CT scan"),
    ("磁共振成像", "magnetic resonance imaging", "radiology", "MRI"),
    ("病变", "lesion", "radiology", ""),
    ("结节", "nodule", "radiology", ""),
]


async def seed_medical_terms():
    db = SessionLocal()
    try:
        existing = db.query(TermEntry).count()
        if existing > 0:
            return  # 已初始化，跳过

        for src, tgt, domain, defn in BUILTIN_TERMS_EN_ZH:
            db.add(TermEntry(
                source_term=src,
                target_term=tgt,
                direction="en_to_zh",
                domain=domain,
                definition=defn,
                source="内置词典",
                is_verified=True,
                priority=1,
            ))

        for src, tgt, domain, defn in BUILTIN_TERMS_ZH_EN:
            db.add(TermEntry(
                source_term=src,
                target_term=tgt,
                direction="zh_to_en",
                domain=domain,
                definition=defn,
                source="内置词典",
                is_verified=True,
                priority=1,
            ))

        db.commit()
    finally:
        db.close()
