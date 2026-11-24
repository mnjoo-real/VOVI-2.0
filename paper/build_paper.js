// KSEF 논문 (.docx) 생성: NODE_PATH=<docx가 설치된 node_modules> node paper/build_paper.js
// 본문 표기:  [@key] 인용(첫 인용 순서로 번호 자동 부여) · ==텍스트== 노란 형광(저자 확인 필요) · **굵게**
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType,
  WidthType, BorderStyle, ShadingType, Footer, Header, PageNumber, VerticalAlign,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const FIG = path.join(ROOT, "paper", "figures");
const MJ = "명조", DU = "돋움", BT = "바탕"; // KSEF 양식(붙임3)의 글꼴 이름 그대로
const BODY = 20;                           // 본문 바탕 10pt (half-points)

// ------------------------------------------------------------ references (key -> text)
const REFS = {
  Kacorri2014: "==Hernisa Kacorri, Matt Huenerfauth, \"Implementation and evaluation of animation controls sufficient for conveying ASL facial expressions,\" Proceedings of the 16th International ACM SIGACCESS Conference on Computers & Accessibility (ASSETS), pp. 261–262, 2014.==",
  Huenerfauth2011: "Matt Huenerfauth, Pengfei Lu, Andrew Rosenberg, \"Evaluating importance of facial expression in American Sign Language and Pidgin Signed English animations,\" Proceedings of the 13th International ACM SIGACCESS Conference on Computers and Accessibility (ASSETS), pp. 99–106, 2011.",
  Aonuki2019: "Yurika Aonuki, \"Adjective intensification in American Sign Language,\" Proceedings of the 2019 Annual Conference of the Canadian Linguistic Association, 2019.",
  Wilbur2012: "Ronnie B. Wilbur, Evie Malaia, Robin A. Shay, \"Degree modification and intensification in American Sign Language adjectives,\" Logic, Language and Meaning (Lecture Notes in Computer Science), 7218, pp. 92–101, 2012.",
  Emmorey2009: "Karen Emmorey, Robin Thompson, Rachael Colvin, \"Eye gaze during comprehension of American Sign Language by native and beginning signers,\" Journal of Deaf Studies and Deaf Education, 14, 2, pp. 237–243, 2009.",
  Muir2005: "Laura J. Muir, Iain E. G. Richardson, \"Perception of sign language and its application to visual communications for deaf people,\" Journal of Deaf Studies and Deaf Education, 10, 4, pp. 390–401, 2005.",
  Kipp2011: "Michael Kipp, Quan Nguyen, Alexis Heloir, Silke Matthes, \"Assessing the deaf user perspective on sign language avatars,\" Proceedings of the 13th International ACM SIGACCESS Conference on Computers and Accessibility (ASSETS), pp. 107–114, 2011.",
  Tartter1981: "Vivien C. Tartter, Kenneth C. Knowlton, \"Perception of sign language from an array of 27 moving spots,\" Nature, 289, pp. 676–678, 1981.",
  Whisper: "Alec Radford, Jong Wook Kim, Tao Xu, Greg Brockman, Christine McLeavey, Ilya Sutskever, \"Robust speech recognition via large-scale weak supervision,\" Proceedings of the 40th International Conference on Machine Learning (ICML), PMLR 202, pp. 28492–28518, 2023.",
  SenseVoice: "Keyu An et al. (FunAudioLLM Team), \"FunAudioLLM: Voice understanding and generation foundation models for natural interaction between humans and LLMs,\" arXiv:2407.04051, 2024.",
  Desai2023: "Aashaka Desai, Lauren Berger, Fyodor O. Minakov, Vanessa Milan, Chinmay Singh, Kriston Pumphrey, Richard E. Ladner, Hal Daumé III, Alex X. Lu, Naomi Caselli, Danielle Bragg, \"ASL Citizen: A community-sourced dataset for advancing isolated sign language recognition,\" Advances in Neural Information Processing Systems 36 (NeurIPS) Datasets and Benchmarks Track, 2023.",
  AIHub: "==한국지능정보사회진흥원, 수어 영상, AI-Hub, 2020, https://aihub.or.kr, 2026년 11월 인용.==",
  Gongu: "한국저작권위원회, 일상생활 수어·전문용어 수어 영상(CC BY), 공유마당, 2022, https://gongu.copyright.or.kr, 2026년 11월 인용.",
  MediaPipe: "Camillo Lugaresi, Jiuqiang Tang, Hadon Nash, Chris McClanahan, Esha Uboweja, Michael Hays, Fan Zhang, Chuo-Ling Chang, Ming Guang Yong, Juhyun Lee, Wan-Teh Chang, Wei Hua, Manfred Georg, Matthias Grundmann, \"MediaPipe: A framework for building perception pipelines,\" arXiv:1906.08172, 2019.",
  Kiwi: "==이민철, Kiwi: 지능형 한국어 형태소 분석기(kiwipiepy), 2024, https://github.com/bab2min/kiwipiepy, 2026년 11월 인용.==",
  NIKL2021: "국립국어원, 한국수어 문법, pp. 55, 124, 207, 211, 국립국어원, 2021.",
  NIKL2018: "원성옥 외, 한국수어 문법 기초 연구, 국립국어원, 2018.",
  Lifeprint: "Bill Vicars, ASL grammar, Lifeprint ASL University, https://www.lifeprint.com/asl101/pages-layout/grammar.htm, 2026년 11월 인용.",
  Gallaudet: "==Clayton Valli (ed.), The Gallaudet Dictionary of American Sign Language, pp. 212, 475, Gallaudet University Press, 2005.==",
  Liddell1989: "Scott K. Liddell, Robert E. Johnson, \"American Sign Language: The phonological base,\" Sign Language Studies, 64, pp. 195–277, 1989.",
  Tyrone2010: "Martha E. Tyrone, Hosung Nam, Elliot Saltzman, Gaurav Mathur, Louis Goldstein, \"Prosody and movement in American Sign Language: A task-dynamics approach,\" Proceedings of Speech Prosody 2010, Chicago, 2010.",
  Sen1968: "Pranab Kumar Sen, \"Estimates of the regression coefficient based on Kendall's tau,\" Journal of the American Statistical Association, 63, 324, pp. 1379–1389, 1968.",
  Zeroth: "==Lucas Jo, Wonkyum Lee, Zeroth-Korean: Korean speech corpus (SLR40), OpenSLR, 2018, https://www.openslr.org/40/, 2026년 11월 인용.==",
  FLEURS: "Alexis Conneau, Min Ma, Simran Khanuja, Yu Zhang, Vera Axelrod, Siddharth Dalmia, Jason Riesa, Clara Rivera, Ankur Bapna, \"FLEURS: Few-shot learning evaluation of universal representations of speech,\" IEEE Spoken Language Technology Workshop (SLT), pp. 798–805, 2023.",
  LibriSpeech: "Vassil Panayotov, Guoguo Chen, Daniel Povey, Sanjeev Khudanpur, \"LibriSpeech: An ASR corpus based on public domain audio books,\" IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP), pp. 5206–5210, 2015.",
  DEMAND: "Joachim Thiemann, Nobutaka Ito, Emmanuel Vincent, \"The Diverse Environments Multi-channel Acoustic Noise Database (DEMAND): A database of multichannel environmental noise recordings,\" Proceedings of Meetings on Acoustics, 19, 035081, 2013.",
  GTCRN: "==Xiaobin Rong, Tianchi Sun, Xu Zhang, Yuxiang Hu, Changbao Zhu, Jing Lu, \"GTCRN: A speech enhancement model requiring ultralow computational resources,\" IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP), pp. 971–975, 2024.==",
  DPDFNet: "==DPDFNet 음성 향상 모델(sherpa-onnx 배포본), k2-fsa, https://github.com/k2-fsa/sherpa-onnx, 2026년 11월 인용.==",
  ConvTasNet: "Yi Luo, Nima Mesgarani, \"Conv-TasNet: Surpassing ideal time–frequency magnitude masking for speech separation,\" IEEE/ACM Transactions on Audio, Speech, and Language Processing, 27, 8, pp. 1256–1266, 2019.",
  LibriMix: "Joris Cosentino, Manuel Pariente, Samuele Cornell, Antoine Deleforge, Emmanuel Vincent, \"LibriMix: An open-source dataset for generalizable speech separation,\" arXiv:2005.11262, 2020.",
  Asteroid: "Manuel Pariente et al., \"Asteroid: The PyTorch-based audio source separation toolkit for researchers,\" Proceedings of Interspeech 2020, pp. 2637–2641, 2020.",
  pyannote: "Alexis Plaquet, Hervé Bredin, \"Powerset multi-class cross entropy loss for neural speaker diarization,\" Proceedings of Interspeech 2023, pp. 3222–3226, 2023.",
  sherpa: "k2-fsa, sherpa-onnx, https://github.com/k2-fsa/sherpa-onnx, 2026년 11월 인용.",
  fasterwhisper: "SYSTRAN, faster-whisper, https://github.com/SYSTRAN/faster-whisper, 2026년 11월 인용.",
  CAMpp: "==Hui Wang, Siqi Zheng, Yafeng Chen, Luyao Cheng, Qian Chen, \"CAM++: A fast and efficient network for speaker verification using context-aware masking,\" Proceedings of Interspeech 2023, pp. 5301–5305, 2023.==",
  WeSpeaker: "==Hongji Wang, Chengdong Liang, Shuai Wang, Zhengyang Chen, Binbin Zhang, Xu Xiang, Yanlei Deng, Yanmin Qian, \"WeSpeaker: A research and production oriented speaker embedding learning toolkit,\" IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP), 2023.==",
  Vaswani2017: "Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Łukasz Kaiser, Illia Polosukhin, \"Attention is all you need,\" Advances in Neural Information Processing Systems 30 (NeurIPS), pp. 5998–6008, 2017.",
  Peng2018: "Yi-Hao Peng, Ming-Wei Hsi, Paul Taele, Ting-Yu Lin, Po-En Lai, Leon Hsu, Tzu-chuan Chen, Te-Yen Wu, Yu-An Chen, Hsien-Hui Tang, Mike Y. Chen, \"SpeechBubbles: Enhancing captioning experiences for deaf and hard-of-hearing people in group conversations,\" Proceedings of the 2018 CHI Conference on Human Factors in Computing Systems, pp. 1–10, 2018.",
  Olwal2020: "Alex Olwal, Kevin Balke, Dmitrii Votintcev, Thad Starner, Paula Conn, Bonnie Chinh, Benoit Corda, \"Wearable Subtitles: Augmenting spoken communication with lightweight eyewear for all-day captioning,\" Proceedings of the 33rd Annual ACM Symposium on User Interface Software and Technology (UIST), pp. 1108–1120, 2020.",
  XRAI: "Speech Technology, XRAI Glass provides captions for conversations, Information Today, 2022, https://www.speechtechmag.com/Articles/News/Speech-Technology-News/XRAI-Glass-Provides-Captions-for-Conversations-154208.aspx, 2026년 11월 인용.",
  ExpertAI: "김성휘, 뮤지컬 보며 썼더니 실시간 자막이…CES에 뜬 '착한 스마트 안경', 머니투데이 유니콘팩토리, 2025, https://www.unicornfactory.co.kr/article/2025011009403162220, 2026년 11월 인용.",
  Guo2023: "Yunqi Guo, Jinghao Zhao, Boyan Ding, Congkai Tan, Weichong Ling, Zhaowei Tan, Jennifer Miyaki, Hongzhe Du, Songwu Lu, \"Sign-to-911: Emergency call service for sign language users with assistive AR glasses,\" Proceedings of the 29th Annual International Conference on Mobile Computing and Networking (MobiCom), pp. 1–15, 2023.",
  Cai2025: "Yongxiang Cai, Taiting Lu, Zhenghao Li, Hao Zhou, Kenneth DeHaan, Xuhai Xu, Mahanth Gowda, Yincheng Jin, \"SignGlass: First-person view comprehensive and generalizable ASL translation using wearable glass,\" Proceedings of the 38th Annual ACM Symposium on User Interface Software and Technology (UIST), pp. 1–17, 2025.",
  MOHW2025: "보건복지부 장애인정책과, 2024년 등록장애인 263만 1천 명, 전체 인구 대비 5.1%(보도자료), 보건복지부, 2025, https://www.mohw.go.kr/board.es?mid=a10503010100&bid=0027&act=view&list_no=1485363, 2026년 11월 인용.",
  KEAD2025: "한국장애인고용공단, 2024년 하반기 장애인경제활동실태조사 결과 발표(보도자료), 한국장애인고용공단, 2025, https://www.kead.or.kr/bbs/bodo/bbsView.do?bbsCnId=206203&menuId=MENU0893, 2026년 11월 인용.",
  KOSTAT2024: "임소현, 용윤신, 취업자 증가폭 4개월만에 10만명 아래로…실업자도 증가 전환(통계청 「2024년 10월 고용동향」 보도), 뉴시스, 2024, https://www.newsis.com/view/NISX20241113_0002956764, 2026년 11월 인용.",
  Segye2023: "김나현, 윤준호, 한 달 800건 넘게 수어 통역도… 격무에 이직 빈번 농인만 속앓이, 세계일보, 2023, https://www.segye.com/newsView/20230530514742, 2026년 11월 인용.",
  KSLAct: "대한민국, 한국수화언어법(법률 제13978호, 2016년 제정), 국가법령정보센터, https://www.law.go.kr/법령/한국수화언어법, 2026년 11월 인용.",
  Jain2015: "Dhruv Jain, Leah Findlater, Jamie Gilkeson, Benjamin Holland, Ramani Duraiswami, Dmitry Zotkin, Christian Vogler, Jon E. Froehlich, \"Head-mounted display visualizations to support sound awareness for the deaf and hard of hearing,\" Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI), pp. 241–250, 2015.",
  Jain2018: "==Dhruv Jain et al., \"Exploring augmented reality approaches to real-time captioning: A preliminary autoethnographic study,\" Proceedings of the 2018 ACM Conference Companion Publication on Designing Interactive Systems (DIS Companion), 2018.==",
  Guo2020: "Ru Guo, Yiru Yang, Johnson Kuang, Xue Bin, Dhruv Jain, Steven Goodman, Leah Findlater, Jon Froehlich, \"HoloSound: Combining speech and sound identification for deaf or hard of hearing users on a head-mounted display,\" Proceedings of the 22nd International ACM SIGACCESS Conference on Computers and Accessibility (ASSETS), 2020.",
  HearingTracker: "HearingTracker, Hear with your eyes: A review of live captioning glasses, https://www.hearingtracker.com/hearing-glasses/hear-with-your-eyes-five-ar-live-captioning-glasses, 2026년 11월 인용.",
  Pataca2023: "Caluã de Lacerda Pataca, Matthew Watkins, Roshan Peiris, Sooyeon Lee, Matt Huenerfauth, \"Visualization of speech prosody and emotion in captions: Accessibility for deaf and hard-of-hearing users,\" Proceedings of the 2023 CHI Conference on Human Factors in Computing Systems, 2023.",
  Berke2020: "Larwan Berke, William Thies, Danielle Bragg, \"Chat in the Hat: A portable interpreter for sign language users,\" Proceedings of the 22nd International ACM SIGACCESS Conference on Computers and Accessibility (ASSETS), 2020.",
  Mathew2022: "==R. Mathew, B. Mak, W. Dannels, \"Access on Demand: Real-time, multi-modal accessibility for the deaf and hard-of-hearing based on augmented reality,\" Proceedings of the 24th International ACM SIGACCESS Conference on Computers and Accessibility (ASSETS), Experience Report, 2022.==",
  Luo2022: "==Luo et al., \"Avatar Interpreter: Improving classroom experiences for deaf and hard-of-hearing people based on augmented reality,\" CHI Conference on Human Factors in Computing Systems Extended Abstracts (CHI EA), 2022.==",
  Nguyen2021: "Lan Thao Nguyen, Florian Schicktanz, Aeneas Stankowski, Eleftherios Avramidis, \"Evaluating the translation of speech to virtually-performed sign language on AR glasses,\" 13th International Conference on Quality of Multimedia Experience (QoMEX), 2021.",
  Hu2022: "==Hu et al., \"A speech-driven sign language avatar animation system for hearing impaired applications,\" Proceedings of the 31st International Joint Conference on Artificial Intelligence (IJCAI), Demo Track, 2022.==",
  KSLAvatarMT: "==머니투데이, 금융 FAQ 수어 상담 AI 아바타 관련 기사(제목 확인 필요), 2025, https://www.mt.co.kr/future/2025/01/15/2025010914322758373, 2026년 11월 인용.==",
  KSLAvatarSeoul: "==서울신문, 공공 안내 AI 수어 아바타 관련 기사(제목 확인 필요), 2026, https://m.seoul.co.kr/news/economy/2026/05/27/20260527500189, 2026년 11월 인용.==",
  EgoSLD: "==Ego-SLD: A video dataset of egocentric action recognition for Bengali sign language detection, IEEE DataPort, https://ieee-dataport.org/node/14595, 2026년 11월 인용.==",
  RPiGlasses: "Raspberry Pi, Sign language translation glasses, Raspberry Pi News, https://www.raspberrypi.com/news/sign-language-translation-glasses/, 2026년 11월 인용.",
  Dinh2025: "==Dinh et al., \"Sign language recognition: A large-scale multi-view dataset and comprehensive evaluation,\" Proceedings of the IEEE/CVF Winter Conference on Applications of Computer Vision (WACV), 2025.==",
  Ko2019: "Sang-Ki Ko, Chang Jo Kim, Hyedong Jung, Choongsang Cho, \"Neural sign language translation based on human keypoint estimation,\" Applied Sciences, 9, 13, 2683, 2019.",
  AIHubKSL2024: "==(저자 확인 필요), DNN 기반 수어 번역, 한국빅데이터학회지, 2024, https://koreascience.kr/article/JAKO202427040051713.pdf, 2026년 11월 인용.==",
  Ivanko2025: "==Denis Ivanko, Dmitry Ryumin, (수어↔음성 양방향 자동 번역 시스템, 제목 확인 필요), The International Archives of the Photogrammetry, Remote Sensing and Spatial Information Sciences, XLVIII-2-W9, p. 131, 2025.==",
  Buccellato2025: "==Buccellato et al., (모바일 양방향 소통 앱, 제목 확인 필요), IEEE International Smart Cities Conference (ISC2), 2025, doi:10.1109/ISC266238.2025.11293256.==",
  Israr2011: "Ali Israr, Ivan Poupyrev, \"Tactile Brush: Drawing on skin with a tactile grid display,\" Proceedings of the SIGCHI Conference on Human Factors in Computing Systems (CHI), pp. 2019–2028, 2011.",
  Kerdegari2016: "==Hamideh Kerdegari, Yeongmi Kim, Tony J. Prescott, \"Centralizing bias and the vibrotactile funneling illusion on the forehead,\" Haptics: Perception, Devices, Control, and Applications (EuroHaptics), Lecture Notes in Computer Science, 2016.==",
  Nakamura2022: "==(저자 확인 필요), \"Evaluation of spatial directional guidance using cheek haptic stimulation in a virtual environment,\" Frontiers in Computer Science, 4, 2022.==",
  Knapp1976: "Charles H. Knapp, G. Clifford Carter, \"The generalized correlation method for estimation of time delay,\" IEEE Transactions on Acoustics, Speech, and Signal Processing, 24, 4, pp. 320–327, 1976.",
  DiBiase2000: "==Joseph H. DiBiase, A high-accuracy, low-latency technique for talker localization in reverberant environments using microphone arrays, Ph.D. thesis, Brown University, 2000.==",
  Wilson1927: "Edwin B. Wilson, \"Probable inference, the law of succession, and statistical inference,\" Journal of the American Statistical Association, 22, 158, pp. 209–212, 1927.",
};
const order = [];
function cite(key) {
  if (!REFS[key]) throw new Error("unknown ref " + key);
  if (!order.includes(key)) order.push(key);
  return order.indexOf(key) + 1;
}

// ------------------------------------------------------------ inline markup -> runs
// figures / tables in the order they appear; the text refers to them as {fig:key} / {tab:key}
const FIG_ORDER = ["pipeline", "proto", "glasses", "nmm_channels", "sentences", "intensity", "renderer", "srp", "stt_ko", "stt_en",
                   "denoise", "overlap", "latency", "recog", "ksl"];
const TAB_ORDER = ["compare", "roles", "dict", "nmm", "exp", "stt", "overlap"];
function ref(kind, key) {
  const i = (kind === "fig" ? FIG_ORDER : TAB_ORDER).indexOf(key);
  if (i < 0) throw new Error("unknown " + kind + " " + key);
  return i + 1;
}
function runs(text, o = {}) {
  const size = o.size || BODY, font = o.font || BT;
  text = text.replace(/\{(fig|tab):(\w+)\}/g, (_, k, key) => String(ref(k, key)));
  text = text.replace(/\[@([\w,@ ]+)\]/g, (_, ks) =>
    "[" + ks.split(",").map(k => cite(k.trim().replace(/^@/, ""))).join(", ") + "]");
  const out = [];
  const re = /(==[^=]+==|\*\*[^*]+\*\*|\^\{[^}]+\})/g;
  let last = 0, m;
  const push = (t, extra = {}) => t && out.push(new TextRun({
    text: t, size, bold: o.bold || extra.bold, italics: o.italics, highlight: extra.hl ? "yellow" : undefined,
    superScript: extra.sup,
    font: { ascii: font, eastAsia: font, hAnsi: font, cs: font },
  }));
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index));
    const s = m[0];
    if (s.startsWith("^{")) push(s.slice(2, -1), { sup: true });
    else if (s.startsWith("==")) push(s.slice(2, -2), { hl: true });
    else push(s.slice(2, -2), { bold: true });
    last = m.index + s.length;
  }
  push(text.slice(last));
  return out;
}

const children = [];
// ------------------------------------------------------------ markdown copy (paper/VoVi_KSEF_논문.md)
const md = [];
let mdTitle = null;                       // consecutive title lines (size 28) -> one heading
function mdInline(text) {
  text = text.replace(/\{(fig|tab):(\w+)\}/g, (_, k, key) => String(ref(k, key)));
  text = text.replace(/\[@([\w,@ ]+)\]/g, (_, ks) =>
    "[" + ks.split(",").map(k => cite(k.trim().replace(/^@/, ""))).join(", ") + "]");
  return text.replace(/==([^=]+)==/g, "<mark>$1</mark>").replace(/\^\{([^}]+)\}/g, "<sup>$1</sup>");
}
function mdFlushTitle() {
  if (mdTitle) { md.push(mdTitle.level + " " + mdTitle.lines.join(" "), ""); mdTitle = null; }
}
function mdPush(...lines) { mdFlushTitle(); md.push(...lines); }
let mdTitleCount = 0;
function mdP(text, o) {
  const t = mdInline(text);
  if (o.size === 28) {                      // title lines: Korean title = #, English title = ### (subtitle)
    if (!mdTitle) { mdTitleCount += 1; mdTitle = { level: mdTitleCount === 1 ? "#" : "##", lines: [] }; }
    mdTitle.lines.push(t);
    return;
  }
  if (o.align === AlignmentType.CENTER) { mdPush("<p align=\"center\">" + t + "</p>", ""); return; }
  mdPush(t, "");
}
const P = (text, o = {}) => (mdP(text, o), children.push(new Paragraph({
  children: runs(text, o), alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { before: o.before || 0, after: o.after ?? 60, line: o.line || 300 },
  indent: o.noIndent ? undefined : { firstLine: o.firstLine ?? 200 },
  keepNext: o.keepNext,
})));
const H1 = t => (mdPush("## " + mdInline(t), ""), children.push(new Paragraph({
  children: runs(t, { size: 22, bold: true, font: BT }), spacing: { before: 240, after: 100 }, keepNext: true,
})));
const H2 = t => (mdPush("### " + mdInline(t), ""), children.push(new Paragraph({
  children: runs(t, { size: 20, bold: true, font: BT }), spacing: { before: 140, after: 60 }, keepNext: true,
})));
const H3 = t => (mdPush("#### " + mdInline(t), ""), children.push(new Paragraph({
  children: runs(t, { size: 19, bold: true, font: BT }), spacing: { before: 100, after: 40 }, keepNext: true,
})));
const Bul = t => (mdPush("- " + mdInline(t), ""), children.push(new Paragraph({
  children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 30, line: 290 },
  indent: { left: 360, hanging: 200 },
})));

function pngSize(file) {
  const b = fs.readFileSync(file);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
let figN = 0, tabN = 0;
function Fig(file, caption, widthCm = 16) {
  const key = file.replace(/^fig\d+_/, "").replace(/\.png$/, "");
  if (FIG_ORDER[figN] !== key) throw new Error(`figure order: expected ${FIG_ORDER[figN]}, got ${key}`);
  const f = path.join(FIG, file);
  const [w, h] = pngSize(f);
  const W = Math.round(widthCm / 2.54 * 96);
  figN += 1;
  mdPush(`![그림 ${figN}](figures/${file})`, "", `**그림 ${figN}.** ` + mdInline(caption), "");
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40 }, keepNext: true,
    children: [new ImageRun({ type: "png", data: fs.readFileSync(f), transformation: { width: W, height: Math.round(W * h / w) } })],
  }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 160, line: 260 },
    children: [...runs(`그림 ${figN}. `, { size: 17, bold: true }), ...runs(caption, { size: 17 })],
  }));
  return figN;
}
const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
function Tab(key, caption, header, rows, widthsCm, note) {
  if (TAB_ORDER[tabN] !== key) throw new Error(`table order: expected ${TAB_ORDER[tabN]}, got ${key}`);
  tabN += 1;
  {
    const c = t => mdInline(String(t)).replace(/\|/g, "\\|") || " ";
    mdPush(`**표 ${tabN}.** ` + mdInline(caption), "", "| " + header.map(c).join(" | ") + " |",
           "|" + header.map(() => "---").join("|") + "|", ...rows.map(r => "| " + r.map(c).join(" | ") + " |"), "");
    if (note) mdPush(mdInline(note), "");
  }
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 140, after: 60 }, keepNext: true,
    children: [...runs(`표 ${tabN}. `, { size: 17, bold: true }), ...runs(caption, { size: 17 })],
  }));
  const tw = widthsCm.map(c => Math.round(c / 2.54 * 1440));
  const total = tw.reduce((a, b) => a + b, 0);
  const cell = (t, i, head, last) => new TableCell({
    width: { size: tw[i], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 30, bottom: 30, left: 60, right: 60 },
    shading: head ? { type: ShadingType.CLEAR, fill: "EEEEEE", color: "auto" } : undefined,
    borders: { top: head ? { style: BorderStyle.SINGLE, size: 8, color: "000000" } : none,
               bottom: (head || last) ? { style: BorderStyle.SINGLE, size: head ? 4 : 8, color: "000000" } : { style: BorderStyle.SINGLE, size: 2, color: "D0D0D0" },
               left: none, right: none },
    children: [new Paragraph({ alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER, spacing: { after: 0, line: 240 },
      children: runs(String(t), { size: 16, bold: head }) })],
  });
  children.push(new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: tw, alignment: AlignmentType.CENTER,
    rows: [new TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, true, false)) }),
           ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false, ri === rows.length - 1)) }))],
  }));
  if (note) children.push(new Paragraph({ spacing: { before: 40, after: 160, line: 240 }, children: runs(note, { size: 15 }) }));
  else children.push(new Paragraph({ spacing: { after: 100 }, children: [] }));
  return tabN;
}

// ============================================================ 제목 · 저자
const C = AlignmentType.CENTER;
P("VOVI: 양방향 멀티모달 실시간 수어 번역 안경", { size: 28, bold: true, font: MJ, align: C, noIndent: true, after: 120 });
P("이민주^{1*}, 이재원^{2}", { size: 20, font: DU, align: C, noIndent: true, after: 0 });
P("^{1}민족사관고등학교, ^{2}The Walker School", { size: 20, font: DU, align: C, noIndent: true, after: 280 });
P("VOVI: Two-way Multimodal Live Sign Language", { size: 28, bold: true, font: MJ, align: C, noIndent: true, after: 0 });
P("Translator Glasses", { size: 28, bold: true, font: MJ, align: C, noIndent: true, after: 120 });
P("Minjoo Lee^{1*}, Jaewon Lee^{2}", { size: 20, font: DU, align: C, noIndent: true, after: 0 });
P("^{1}Korean Minjok Leadership Academy, ^{2}The Walker School", { size: 20, font: DU, align: C, noIndent: true, after: 280 });

// ============================================================ 요약 / Abstract
const YOYAK = "농인과 청인의 대화는 한쪽으로 기울어 있다. 자막 앱은 농인이 청인의 말을 읽도록 돕지만, 청인은 농인의 수어를 이해하지 못한다. 본 연구는 농인과 청인이 서로 다른 기능의 안경을 쓰고 대화하는 양방향 시스템을 개발하였다. 농인용 안경은 청인의 말을 화자별 자막과 한국수어·미국수어 아바타로 보여 주고, 청인용 안경은 카메라로 농인의 수어를 인식해 글자로 보여 준다. GPU 없는 노트북 한 대가 두 안경을 Wi-Fi로 함께 다룬다. 회의 소음 0 dB에서 한국어 음성 인식 오류율은 22.4%(Whisper small 47.9%)였고, 자막은 발화 종료 후 0.39 s, 수어는 0.55 s(중앙값)에 시작되었다. 고립 수어 인식은 처음 보는 수어자 기준 미국수어 500단어에서 80.8%, 한국수어 2,771단어에서 41.9%였고, 안경 카메라 시점 시뮬레이션에서는 해상도·거리보다 옆 각도와 머리 흔들림이 정확도를 크게 낮추었다.";
const ABS = "Conversation between deaf and hearing people is one-sided: caption apps help a deaf person read speech, but the hearing person still cannot understand signing. We developed a two-way system in which the deaf and the hearing person wear glasses with different functions. The deaf person's glasses show the hearing person's speech as speaker-attributed captions and a Korean (KSL) or American Sign Language (ASL) avatar; the hearing person's glasses carry a camera, and the deaf person's signs are recognized and shown as text. One laptop without a GPU serves both glasses over Wi-Fi. In 0 dB meeting noise, the Korean character error rate of speech recognition was 22.4% (Whisper small: 47.9%), and captions and signing started a median of 0.39 s and 0.55 s after the end of speech. Isolated sign recognition for unseen signers reached 80.8% top-1 over 500 ASL signs and 41.9% over 2,771 KSL signs. In a simulation of the glasses camera's viewpoint, a side view and head motion lowered accuracy far more than low resolution or distance.";
const absPara = (label, text, after) => (mdPush(`**${label}** ` + mdInline(text), ""), children.push(new Paragraph({
  alignment: AlignmentType.JUSTIFIED, spacing: { after, line: 240 },
  children: [...runs(label + " ", { size: 18, bold: true, font: MJ }), ...runs(text, { size: 18, font: MJ })] })));
absPara("요 약", YOYAK, 200);
absPara("Abstract", ABS, 200);
absPara("Key Words :", "Deaf and Hard of Hearing, Head-mounted Display, Sign Language Avatar, Sign Language Recognition, Two-way Communication", 300);

// ============================================================ 1. 서론
H1("1. 서론");
P("농인과 청인이 대화할 때 정보는 한쪽 방향으로만 잘 흐른다. 실시간 자막 앱은 청인의 말을 글자로 바꾸어 농인이 읽게 해 주지만, 농인이 수어로 답하면 대부분의 청인은 이해하지 못한다. 그래서 농인은 휴대폰에 글을 써서 보여 주거나 수어 통역을 기다려야 하고, 대화는 농인 쪽이 더 많은 수고를 들이는 구조가 된다. 전문 수어 통역은 비용이 높고, 즉석에서 이루어지는 대화에서는 구하기 어렵다[@Cai2025]. 국내에서도 2022년 말 각 시·도 수어통역센터에는 평균 3~4명의 청인 통역사와 1명의 농인 통역사가 근무했으며, 같은 해 중증 청각장애인은 8만 8,668명이었다[@Segye2023]. 이 문제는 적지 않은 사람에게 해당한다. 2024년 말 국내 등록장애인 263만 1천 명 중 청각장애는 16.8%로 지체장애 다음으로 많은 유형이고, 그해 새로 등록된 장애인 중에서는 청각장애가 31.7%로 가장 많았다[@MOHW2025]. 의사소통의 어려움은 일자리와도 이어진다. 2024년 10월 기준 15세 이상 장애인의 고용률은 34.5%로[@KEAD2025], 같은 달 전체 인구의 고용률 63.3%[@KOSTAT2024]의 절반 수준이다(장애 유형 전체 기준). 또한 자막은 한 줄의 글자일 뿐, 누가 말했는지와 어떤 어조로 말했는지는 전달하지 못한다.");
P("본 연구는 이 문제의 실제 모습을 확인하기 위해 DHH 직장인 3명에게 업무상 의사소통 경험을 서면으로 물었다. 3명 모두 여러 사람이 동시에 말할 때 자막이 실패한다고 답했고, 2명은 누가 말했는지 표시되기를 원했다. 수어가 주 소통 수단인 응답자는 회의의 결정 사항을 놓치지 않는 것이 가장 중요하다고 했다. 한국수화언어법은 한국수어를 '국어와 동등한 자격을 가진 농인의 고유한 언어'로 규정한다[@KSLAct]. 수어를 제1언어로 쓰는 사람에게 한국어 자막은 제2언어이므로, 자막과 함께 수어를 제공하는 것에는 별도의 의미가 있다. ==(이 응답은 연구 동기로만 사용하였다. 사람 대상 조사에 대한 IRB 승인 여부를 대회 규정에 맞게 확인할 것.)==");
P("수어는 손의 움직임만으로 이루어지지 않는다. 눈썹, 고개, 입 모양 같은 비수지 표현이 의문, 부정, 조건과 같은 문법 정보를 나른다. 수어 아바타 연구에서는 얼굴 표정을 넣으면 이해도가 유의하게 오른다는 결과가 보고되었고[@Kacorri2014, Huenerfauth2011], 강조(강도)가 수어 동작의 멈춤과 경로 크기로 표현된다는 것도 측정되었다[@Aonuki2019, Wilbur2012]. 그러나 이러한 근거를 실시간 음성-수어 변환에 적용한 시스템, 특히 한국수어(KSL)를 대상으로 한 시스템은 찾지 못하였다.");
P("본 연구는 농인과 청인이 **서로 다른 기능의 안경**을 쓰고 대화하는 양방향 시스템을 제안한다(그림 {fig:pipeline}, 표 {tab:roles}). 농인이 쓰는 안경은 청인의 말을 화자별 자막과 수어 아바타로 보여 주고, 청인이 쓰는 안경은 카메라로 농인의 수어를 읽어 글자로 보여 준다. 두 안경은 화면 표시, 영상 전송, 진동만 하며, 계산은 GPU 없는 노트북 한 대가 맡는다. 본 연구의 기여는 다음과 같다. 첫째, 두 안경의 역할 분담, 노트북과 안경 사이의 무선 화면·영상 전송, 시판 보안경에 3D 프린팅 받침으로 화면을 단 시제품, 그리고 상을 대화 거리에 맺히게 하는 하프 미러 광학 모듈 설계로 이루어진 **양방향 안경 시스템**을 만들었다. 둘째, 농인용 안경을 위해 음성 인식 엔진, 소음 제거, 겹친 발화 분리, 목소리 화자 인식을 **같은 조건에서 비교하는 벤치마크**로 설계를 결정하였다. 셋째, 공개 데이터로 수어 사전을 구축하고, 한국수어·미국수어 문법 근거에 맞춘 **문장 비수지 표지**와 정도 부사·목소리 운율에서 추정한 **강도 표현**을 아바타에 구현하였다. 넷째, 청인용 안경을 위해 미국수어·한국수어 **고립 수어 인식기**를 만들어 처음 보는 수어자 기준으로 평가하고(한국수어는 학습 수어자 수에 따른 변화까지), 청인이 쓴 안경의 카메라 시점에서 정확도가 어떻게 변하는지 시뮬레이션하여 카메라 설계의 근거를 얻었다. 다섯째, 자막과 아바타를 보는 시선을 빼앗지 않고 말하는 사람의 방향을 알리도록, 안경 다리의 **진동 모터 2개**와 **마이크 4개의 방향 추정**을 설계·구현하였다(사람 대상 시험 전).");

// ============================================================ 2. 관련 연구
H1("2. 관련 연구");
H2("2.1 수어 인지와 아바타의 얼굴 표현");
P("농인은 수어를 볼 때 시선의 대부분을 상대의 얼굴에 둔다[@Emmorey2009, Muir2005]. 손은 주변시로 읽고, 얼굴에서는 문법과 감정 정보를 읽는다는 뜻이다. 아바타 연구에서도 얼굴 표현의 중요성이 반복해서 확인되었다. 문법적 얼굴 표현을 넣은 아바타는 넣지 않은 아바타보다 이해도가 높았지만[@Kacorri2014], 의문 표정이 화난 얼굴처럼 보이면 오히려 이해도가 떨어졌다[@Huenerfauth2011]. 농인 사용자 평가에서는 입 모양이 없거나 어긋날 때 가장 거슬린다는 응답이 나왔다[@Kipp2011]. 한편 손과 얼굴의 점 27개만으로도 수어 소통이 가능하다는 결과[@Tartter1981]는, 사실적인 3D 아바타가 아니어도 핵심 정보만 정확히 그리면 수어가 전달될 수 있음을 시사한다. 본 연구의 선화(line-art) 렌더러는 이 근거에 따라 설계되었다.");
H2("2.2 수어의 강도 표현");
P("미국수어(ASL)에서 형용사를 강조하면 수어의 시작 멈춤과 끝 멈춤이 길어지고, 두 멈춤 사이의 경로가 커지지만 이동 속도는 빨라지지 않는다[@Aonuki2019]. 강조된 수어는 늦게 출발하고, 미간을 찌푸리거나 고개를 기울이며, 입은 손의 이동이 시작될 때 열린다. 또한 ASL에서 VERY는 강조 표현으로 쓰이지 않는다[@Wilbur2012]. 한국수어 문법서는 수동의 속도, 강세, 반복이 부사적 의미를 만들고, 별도의 부사 없이 동작의 크기와 빠르기 변화 및 비수지 표현(예: 양쪽 볼 부풀림)으로 정도를 나타낸다고 기술한다[@NIKL2021, NIKL2018]. 규칙 기반 아바타가 이러한 문장 내부의 강도 변화를 실시간으로 반영한 사례는 찾지 못하였다.");
H2("2.3 음성 인식과 겹친 발화");
P("Whisper[@Whisper]는 대규모 약지도 학습으로 소음에 강한 다국어 음성 인식을 보여 주었고, SenseVoice[@SenseVoice]는 비자기회귀 구조로 빠른 추론을 내세운다. 그러나 두 모델을 한국어 회의 소음 조건에서, 그리고 저전력 CPU에서 같은 조건으로 비교한 자료는 부족하다. 또한 실제 회의에서는 두 사람이 겹쳐 말하는 일이 잦지만, 일반 자막 앱은 이를 한 줄로 합쳐 버린다.");
H2("2.4 자막 안경과 수어 출력");
P("안경형 디스플레이로 농인을 돕는 연구는 소리 정보를 보여 주는 데서 시작하였다. Jain 등[@Jain2015]은 헤드마운트 디스플레이에 소리의 방향과 종류를 시각화하는 방법을 DHH 참가자 24명과 함께 설계하였고, 이후 HoloLens의 3차원 공간에 자막을 띄우는 연구[@Jain2018]와, 음성 자막과 소리 식별을 함께 보여 주는 HoloSound[@Guo2020]로 이어졌다. SpeechBubbles[@Peng2018]는 AR 헤드마운트 디스플레이에서 말하는 사람 옆에 말풍선 형태로 자막을 띄웠고, DHH 참가자들은 여러 사람이 대화하는 상황에서 이를 기존 자막보다 선호하였다. Wearable Subtitles[@Olwal2020]는 무게 54 g의 3D 프린팅 안경형 디스플레이로 소리를 최대 15시간 동안 자막으로 보여 주었다. Pataca 등[@Pataca2023]은 자막의 글꼴로 운율과 감정을 표시해 자막의 표현력을 높였다. 제품으로는 스마트폰과 연결된 AR 안경에 대화 자막을 띄우고 말하는 사람을 구분하는 XRAI Glass[@XRAI]와, 국내에서 공연 자막과 번역을 제공하는 엑스퍼트아이엔씨의 자막 안경[@ExpertAI]이 있다. 그러나 제품 리뷰에서는 배경 소음과 여러 사람의 발화에 약하고, 많은 제품이 스마트폰·클라우드·구독에 의존한다는 점이 지적되었다[@HearingTracker]. 무엇보다 이들은 모두 청인의 말을 농인에게 전달하는 한 방향만 다루며, 수어를 제1언어로 쓰는 사람에게 필요한 수어 출력이 없다(한계 A).");
P("안경에 수어를 보여 주는 연구도 있다. Chat in the Hat[@Berke2020]은 농인이 AR 안경과 어안 카메라가 달린 모자를 쓰고, 원격 수어 통역사가 안경 화면에 나타나 양방향으로 통역하게 하였다(DHH 9명, 청인 9명). Access on Demand[@Mathew2022]도 AR 안경으로 실시간 자막과 원격 ASL 통역을 제공하였고, Avatar Interpreter[@Luo2022]는 교실에서 수어 통역사 영상을 AR 화면에 동기화해 보여 주었다. 이 방식들은 사람 통역사에 의존하므로 통역의 비용과 가용성 문제가 그대로 남는다. 또 Chat in the Hat에서는 위에서 내려 찍는 카메라 때문에 이마 근처의 수어가 가려졌다. 자동 수어 아바타로는 Nguyen 등[@Nguyen2021]이 음성을 독일수어 아바타로 바꾸어 AR 안경에 보여 주는 방식을 Wizard-of-Oz로 평가했는데, 수용도는 높았지만 손가락 동작 위주의 문장은 이해도가 낮았다. 휴대폰 화면에 음성→수어 아바타를 보여 주는 앱[@Hu2022]과, 금융·공공 안내의 정해진 문장을 수어 아바타로 보여 주는 국내 서비스[@KSLAvatarMT, KSLAvatarSeoul]도 있지만, 국내 서비스는 전문가가 미리 검증한 FAQ 범위로 제한된다. 수어 아바타 연구는 문법적 얼굴 표현과 강도가 중요하다는 근거를 쌓아 왔지만(2.1~2.2절), 즉석 대화의 음성에서 이를 추정해 실시간으로 반영하는 시스템, 특히 한국수어로 보여 주는 시스템은 찾지 못하였다(한계 B, E).");
H2("2.5 착용형 수어 인식과 양방향 시스템");
P("반대 방향인 수어 인식을 안경과 결합한 연구도 최근 등장하였다. Sign-to-911[@Guo2023]은 농인이 쓴 AR 안경과 스마트폰으로 911 상담원과의 통화를 ASL↔영어로 양방향 통역하며, 상담원의 말은 안경 속 3D 아바타의 수어로 보여 준다. 그러나 상담원은 전화 너머에 있으므로 마주 보는 대화는 아니다. SignGlass[@Cai2025]는 농인이 쓴 안경에 카메라 3개를 달아 자기 손과 얼굴을 1인칭 시점으로 찍고, 머리 흔들림에 강한 인식 모델로 처음 보는 사용자에게 단어 오류율 16.98%를 얻었다. 1인칭 시점의 방글라데시 수어 데이터(16단어, 12명)[@EgoSLD]도 공개되었다. 이 연구들에서 안경은 수어를 하는 농인 한 사람만 쓰고, 청인은 결과를 받을 화면이 따로 필요하다. 청인이 안경을 쓰고 상대를 찍는 사례로는 Raspberry Pi 기반 메이커 프로젝트[@RPiGlasses]가 있지만, ASL 지문자(알파벳)만 인식하고 성능 평가는 보고하지 않았다.");
P("수어 인식 데이터도 대부분 고정 카메라에서 수집되었다. ASL Citizen[@Desai2023]은 수어자가 자기 웹캠으로 정면을 녹화한 고립 단어 벤치마크이고, 대규모 다시점 데이터[@Dinh2025]는 여러 시점을 담았지만 카메라가 고정되어 흔들림이 없다. 한국수어에서는 KETI의 응급 상황 데이터(419단어, 105문장)[@Ko2019]가 정면·측면 고정 카메라로 수집되었고, AI-Hub 수어 영상[@AIHub]을 쓴 국내 연구[@AIHubKSL2024]에서는 처음 보는 수어자에 대한 평가나, 학습 데이터(OpenPose 키포인트)와 다른 실시간 추적기로의 일반화를 명시적으로 보고한 것을 찾지 못하였다. 따라서 대화 상대의 머리에 달린 카메라 시점, 즉 옆 각도와 착용자의 머리 흔들림이 있는 조건에서의 인식 성능(한계 C)과, 한국수어 인식이 처음 보는 수어자와 실시간 추적기에서 얼마나 되는지(한계 D)는 알려져 있지 않다.");
P("안경이 아닌 양방향 번역 시스템도 있다. 수어 인식, 음성 인식, 수어 합성, 음성 합성을 묶은 시스템[@Ivanko2025]과 모바일 양방향 소통 앱[@Buccellato2025]이 그 예이다. 그러나 전자는 의료 문장 84개로 범위가 제한되고, 둘 다 고정된 화면이나 휴대폰을 보아야 하므로 수어 대화의 핵심인 얼굴과 눈맞춤이 끊긴다. 휴대폰을 든 채로는 한 손으로 수어를 해야 한다는 문제도 있다[@Berke2020](한계 F).");
H2("2.6 머리에서의 촉각 방향 표시와 음원 방향 추정");
P("가까이 놓인 진동 모터 두 개를 동시에 울리면 두 모터 사이의 한 점이 진동하는 것처럼 느껴지고, 두 세기의 비율로 그 위치를 옮길 수 있다(팬텀 센세이션). Tactile Brush[@Israr2011]는 두 진폭을 √(1−β), √β로 정해 전체 세기를 일정하게 유지하는 에너지 모델을 제안하였다. 머리에서는 이마의 두 모터 사이에서 느낀 위치가 가운데로 쏠리는 현상[@Kerdegari2016]과, 뺨 자극으로 방향을 안내할 때 좌우가 상하보다 정확하다는 결과[@Nakamura2022]가 보고되었다. 그러나 안경 다리(관자놀이~귀 앞)에서 화자 방향을 진동으로 알린 연구는 찾지 못하였다. 소리의 방향은 두 마이크 신호의 위상 변환 가중 상호상관(GCC-PHAT)[@Knapp1976]으로 도착 시간차를 구하거나, 여러 마이크 쌍의 상관값을 후보 방향마다 합하는 SRP-PHAT[@DiBiase2000]로 추정할 수 있다.");
H2("2.7 연구 공백");
P("표 {tab:compare}는 대표적인 연구·제품과 본 연구를 비교한 것이다. 확인한 문헌과 제품에서는 농인과 청인이 **모두** 안경을 쓰고 역할을 나누어, 청인의 말은 화자별 자막과 수어로, 농인의 수어는 글자로 서로에게 전달하는 착용형 시스템을 찾지 못하였다. 본 연구는 이 구조를 구현하면서 다음 공백을 다룬다. (1) 두 사람이 모두 쓰는 역할 분담형 양방향 안경(3.1~3.2절), (2) 대화 상대의 머리 카메라 시점에서 수어 인식이 떨어지는 원인의 분해(E10), (3) 처음 보는 수어자와 다른 추적기 조건에서의 한국수어 인식(E11), (4) 즉석 음성의 문법 비수지 표지와 강도를 반영한 실시간 한국수어 아바타(3.5~3.6절), (5) 저전력 CPU에서 화자 귀속과 겹친 발화 처리를 같은 조건으로 비교한 설계(E3, E7), (6) 안경은 표시와 촬영만 하고 GPU 없는 노트북 한 대가 오프라인으로 계산하는 저비용 구조(3.2절), (7) 인식 결과를 농인에게도 되돌려 보여 주는 확인 고리(3.8절), (8) 화면을 가리지 않고 화자 방향을 알리는 안경 다리 진동(3.7절).");
Tab("compare", "기존 연구·제품과 본 연구의 비교", ["기준", "자막 안경[@XRAI, Olwal2020]", "Chat in the Hat[@Berke2020]", "Sign-to-911[@Guo2023]", "SignGlass[@Cai2025]", "비착용 양방향[@Ivanko2025]", "본 연구"], [
  ["청인 → 농인", "자막", "사람 통역", "아바타", "–", "아바타", "화자별 자막 + KSL/ASL 아바타"],
  ["농인 → 청인", "–", "사람 통역", "자동", "자동", "자동", "자동 (청인용 안경에 글자)"],
  ["안경 착용자", "농인", "농인", "농인", "농인", "없음", "농인 + 청인 (역할 분담)"],
  ["수어 인식 카메라 시점", "–", "농인 머리 위", "농인 쪽", "농인 1인칭", "고정", "대화 상대(청인)의 머리"],
  ["사람 통역사", "–", "필요", "불필요", "불필요", "불필요", "불필요"],
  ["비수지 문법·강도", "–", "(사람)", "확인 못 함", "–", "제한적", "문법 표지 + 정도 부사·운율 강도"],
  ["화자 귀속·방향", "일부", "–", "–", "–", "–", "얼굴 + 목소리 화자, 방향 화살표·진동"],
  ["겹친 발화", "–", "–", "–", "–", "–", "겹칠 때만 분리"],
  ["한국수어", "–", "–", "–", "–", "–", "출력 + 인식"],
  ["계산 장치", "휴대폰·클라우드", "원격 통역", "휴대폰", "휴대폰·서버", "PC", "GPU 없는 노트북 1대 (오프라인)"],
  ["상대 얼굴을 보며 대화", "○", "○", "(전화)", "○", "×", "○ (상이 1.5 m에 맺힘)"],
], [2.5, 2.0, 2.0, 2.0, 2.0, 2.0, 3.5], "–: 해당 기능이 없거나 문헌에서 확인하지 못함.");

// ============================================================ 3. 양방향 안경 시스템
H1("3. 양방향 안경 시스템");
H2("3.1 시스템 개요");
P("그림 {fig:pipeline}은 시스템의 전체 구성이고, 표 {tab:roles}는 두 안경의 역할이다. 청인의 말은 노트북 마이크로 들어와 음성 인식(STT)을 거쳐 텍스트가 되고, 문장 유형 판별, 글로스(수어 단어열) 변환, 강도 추정을 거쳐 수어 아바타로 그려진다. 동시에 카메라 영상과 목소리로 말하는 사람을 찾는다. 이 결과는 하나의 화면(화자 방향 화살표, 화자 이름, 수어 아바타, 자막)으로 합쳐져 농인용 안경에 전송되고, 화자의 방향은 안경 다리의 진동으로도 전달된다(3.7절). 반대 방향으로는 청인용 안경의 카메라가 농인을 찍어 보내면, 노트북이 수어를 인식해 그 글자를 청인용 안경에 보낸다. 같은 인식 결과는 농인용 안경에도 작게 표시되어, 농인이 자기 수어가 제대로 전달되었는지 확인할 수 있다. 모든 처리는 Intel Core i7-7820HQ(4코어, GPU 없음), macOS, Python 3.12 환경에서 이루어졌다. 주요 소프트웨어는 faster-whisper 1.2.1[@fasterwhisper], sherpa-onnx 2.0.1[@sherpa], MediaPipe 0.10.21[@MediaPipe], kiwipiepy[@Kiwi]이다.");
Fig("fig1_pipeline.png", "양방향 안경 시스템의 처리 흐름. 청인의 말은 음성 경로(파랑), 텍스트→수어 경로(주황), 화자 경로(초록)를 거쳐 농인용 안경에 표시되고, 농인의 수어는 수어 인식 경로(보라)를 거쳐 청인용 안경에 표시된다.", 16);
Tab("roles", "두 안경의 역할", ["", "농인용 안경", "청인용 안경"], [
  ["착용자", "농인", "청인"],
  ["입력", "마이크 4개: 화자 방향 (청인의 말은 노트북 마이크로)", "카메라: 상대(농인)의 수어"],
  ["표시", "화자별 자막, 화자 방향 화살표, 화자 이름, 수어 아바타, 내 수어의 인식 결과", "농인이 한 수어를 글자로 (최신 단어 크게, 이전 2개 작게)"],
  ["진동", "다리마다 모터 1개: 화자 방향", "—"],
  ["노트북 처리", "STT, 화자 인식, 방향 추정, 글로스 변환, 비수지·강도, 아바타 렌더링", "키포인트 추적, 수어 분할, 단어 인식"],
  ["하드웨어", "ESP32-S3 Super Mini + 1.69\" LCD, 3M 1611 보안경", "ESP32-S3 Super Mini + 1.69\" LCD + ESP32-CAM, 3M 1611 보안경"],
], [2.6, 6.7, 6.7]);
H2("3.2 안경 하드웨어와 무선 전송");
P("현재 시제품은 시판 보안경(3M 1611, 39 g) 위에 3D 프린팅 받침으로 1.69인치 240×280 LCD를 단 형태이다(그림 {fig:proto}(a)). 받침은 옆 가림막 판, 다리, LCD 케이스가 한 덩어리로 출력되며, 케이블타이 두 개로 오른쪽 옆 가림막에 묶여 LCD를 오른쪽 눈 정면 12 cm에 고정한다. 렌즈 없이 화면을 눈에 가까이 두면 초점이 맞지 않으므로(성인의 근점은 약 25 cm, 10대는 7~10 cm), 착용자가 읽을 수 있는 거리를 고르도록 눈에서 3, 5, 7, 9, 12 cm 거리의 받침도 함께 설계하였다. 이 시제품의 화면은 불투명하고 오른쪽 눈 시야의 약 13°를 가린다. 작은 화면에서는 수어 아바타만 가운데에 크게 보여 주는 화면 배치를 기본으로 하였다. 화면은 240급을 골랐는데, 128×128 화면에서는 수어 아바타의 손가락이 뭉개지고 240×240에서는 보였기 때문이다(그림 {fig:glasses}(d)).");
P("다음 단계로, 상대를 보면서 화면을 읽을 수 있는 광학 모듈을 설계하였다(그림 {fig:glasses}). 접은 돋보기와 하프 미러 구조이다. LCD의 빛은 45° 거울에서 꺾여 볼록렌즈(f 약 110 mm, 지름 50 mm)를 지나고, 눈 앞 30 mm의 50:50 하프 미러에서 반사되어 눈에 들어간다. 바깥 풍경은 하프 미러를 그대로 통과하므로 착용자는 대화 상대의 얼굴을 보면서 화면을 읽는다. 상이 1.5 m 앞, 즉 대화 상대가 있는 거리에 떠 보이도록 LCD–렌즈 거리를 102.5 mm로 계산하였고, 시야각은 15.4°이다. 계산 과정에서 LCD가 1 mm만 움직여도 상의 거리가 1.3~1.8 m로 바뀐다는 것을 확인해, LCD 받침이 미끄러지며 초점을 맞추도록 설계하였다. 또 하우징이 얼굴 옆면과 부딪히지 않게 하면 광축이 눈에서 멀어져 더 큰 렌즈가 필요해진다. 이를 줄이기 위해 지름 30 mm, f 75 mm 렌즈를 쓰는 소형 설계(모듈 약 77×74×63 mm, 시야각 22°)도 만들었으나, 렌즈를 구하지 못해 아직 제작하지 않았다. 모든 부품은 OpenSCAD로 파라메트릭하게 설계하였다.");
P("안경의 ESP32-S3는 계산하지 않는다. 두 안경 모두 ESP32-S3 Super Mini를 쓰며, 같은 펌웨어에서 역할(농인용·청인용)만 바꾼다. 노트북이 농인용 안경의 화면을 그려 JPEG로 보내면 안경은 표시만 하고, 청인용 안경에 단 카메라 보드(ESP32-CAM, OV2640)는 카메라 영상을 VGA JPEG로 노트북에 보낸다. 두 방향 모두 받는 쪽이 응답을 보낸 뒤에야 다음 프레임을 보내고, 보내는 쪽은 항상 가장 최신 프레임을 고른다. 그래서 무선 링크가 느려도 지연이 쌓이지 않고 프레임 수만 줄어든다. 노트북 한 대가 두 안경과 동시에 연결된다. 하드웨어 없이도 전체 흐름을 시험할 수 있도록 안경 에뮬레이터(노트북 창에 안경 화면을 띄우고, 웹캠이나 동영상을 안경 카메라 대신 보냄)를 만들어, 두 안경의 동시 연결, 청인용 안경 카메라 영상의 15 fps 수신, 인식 결과의 청인용 화면 전송을 확인하였다. 농인용·청인용·카메라 펌웨어 세 가지는 컴파일까지 확인하였고, 부품의 출력·조립과 착용 시험은 진행 중이다.");
Fig("fig13_proto.png", "시제품과 농인용 안경의 방향 전달. (a) 3M 1611 보안경 + 일체형 받침으로 LCD를 눈 앞 12 cm에 고정(CAD), (b) 마이크 4개와 진동 모터 2개의 배치(위에서 본 모습), (c) 화자 방향 θ에 따라 노트북이 명령하는 두 모터의 세기(설계값, 지각값 아님). 회색 띠는 뒤쪽으로, 두 번 짧게 울린다.", 16);
Fig("fig11_glasses.png", "다음 단계의 광학 모듈 설계(OpenSCAD 렌더링). (a) LCD → 45° 거울 → 렌즈 → 하프 미러 → 눈으로 가는 광로, (b) 한쪽 눈 모듈 내부, (c) 양쪽 눈 안경 조립, (d) 같은 순간의 농인용 안경 화면을 128×128과 240×240으로 그린 결과.", 14);
H2("3.3 농인용 안경 ① 음성 인식과 화자 표시");
P("VAD는 30 ms 프레임의 에너지를 계산하고 소음 바닥값을 추적하여, 바닥값보다 10 dB 이상 크면 음성으로 본다. 700 ms 동안 침묵이 이어지면 구간을 끝내고, 한 구간은 최대 15 s이다. STT 엔진은 5장의 실험 결과에 따라 언어별로 정하였다. 한국어는 SenseVoice-Small(int8, sherpa-onnx), 영어는 Whisper small.en(int8, faster-whisper)을 기본값으로 쓴다. SenseVoice의 한국어 출력은 조사와 어미가 띄어지는 문제(예: \"회의 는 시작 합니다\")가 있어 Kiwi 형태소 분석기로 띄어쓰기를 다시 교정한다. 또한 짧은 소음에서 자주 생기는 환각 문구, 회의 단어 목록(바이어스 프롬프트)을 그대로 되풀이한 출력(70% 이상이 프롬프트 단어), 군말만 있는 출력(예: \"The.\", \"Um.\", \"응\", \"음음\")과 단어가 없는 출력(\".\")은 버린다.");
P("화자는 카메라 영상에서 MediaPipe FaceMesh로 최대 4명의 얼굴을 추적하고, 발화 구간 동안 입 열림의 표준편차가 가장 큰 얼굴로 정한다. 머리를 빠르게 움직이면 같은 사람에게 상자가 두 개 생기던 문제는, 같은 프레임에 사라진 얼굴과 새로 나타난 얼굴을 같은 사람으로 이어 붙여 해결하였다. 목소리로도 화자를 구분한다. STT와 동시에 CAM++[@CAMpp] 화자 임베딩을 계산해, 미리 등록한 사람과의 코사인 유사도가 0.55 이상이면 이름을, 아니면 대화 중 생긴 미등록 화자 묶음(유사도 0.45 이상)에 따라 Speaker A, B로 표시한다. 두 기준값은 5.1.4절의 실험으로 정하였다. 화자의 방향 θ는 말하는 얼굴의 화면 속 가로 위치 x로부터 θ = (x/W − ½)·HFOV로 구한다(노트북 카메라의 수평 화각 78°에서 ±39°). 농인용 안경 화면에는 이 방향(왼쪽·오른쪽 화살표)과 이름이 자막과 함께 표시된다.");
H2("3.4 농인용 안경 ② 수어 사전");
P("수어 아바타는 수어 동작을 새로 생성하는 모델이 아니라, 글로스에 맞는 사전 클립을 검색해 클립 사이를 보간으로 잇고 그 위에 규칙 기반 비수지 표지, 강도, 입 모양을 덧입히는 검색 기반 방식이다. 수어 사전은 세 가지 공개 데이터로 만들었다(표 {tab:dict}). 모든 클립은 어깨 중심과 어깨너비를 기준으로 정규화한 키포인트(몸 33점, 양손 각 21점)와 얼굴 표정 채널로 저장된다. 미국수어는 ASL Citizen[@Desai2023]에서 단어마다 후보 영상 최대 3개를 MediaPipe Holistic으로 추적하고, 어깨·손·얼굴이 모두 잡힌 프레임의 비율이 가장 높은 영상을 골랐다. 이 점수가 0.3 미만인 21개는 제외하였다. 표정은 FaceLandmarker의 블렌드셰이프 52개로 추출하였다. 한국수어는 AI-Hub 수어 영상[@AIHub]의 OpenPose 키포인트와 형태소 라벨을 변환하였고, 문장 영상에서는 형태소 구간을 잘라 단어 영상에 없는 수어를 보충하였다. 공유마당의 수어 영상[@Gongu]은 사전에 없는 단어만 골라 1080p 정면 영상을 Holistic과 FaceLandmarker로 추적해 변환하였다.");
Tab("dict", "수어 사전 구성", ["언어", "출처", "원 데이터", "사용 클립 수"], [
  ["ASL", "ASL Citizen", "영상 83,399개, 2,731단어, 수어자 52명", "2,710"],
  ["KSL", "AI-Hub 수어 영상", "단어 3,000개, 문장 2,000개", "3,022 (단어 2,771 + 문장 251)"],
  ["KSL", "공유마당 (CC BY)", "일상생활 3,701개, 전문용어 2,162개", "3,152 (AI-Hub에 없는 단어)"],
], [1.4, 3.2, 6.6, 4.8], "한국수어 사전은 합계 6,174개이다.");
P("사전에 없는 단어는 글자 카드로 보여 준다. 짧은 명사(한글 3음절 이하)를 지문자로 보여 주는 기능도 구현했지만, 지문자 자모 클립을 모두 녹화하기 전까지는 꺼 두었다. 또 '-습니다'는 따로 수어로 하지 않고, '명사 + 하다'는 해당 동사의 수어를 쓴다. 동의어 표(예: 질문 → 묻다, glad → HAPPY)로 사전 단어를 찾는다. ASL의 대명사 he, she, him, her는 옆을 가리키는 동작(IX)으로, this는 앞 아래를 가리키는 동작으로 표현하며[@Gallaudet], \"It is hot\"의 형식상 주어 it은 수어로 하지 않는다.");
H2("3.5 농인용 안경 ③ 문장 비수지 표지");
P("문장 유형은 한국어의 경우 형태소 분석 결과(종결어미, 의문사, 부정어, 연결어미)로, 영어의 경우 규칙으로 판별한다. 판별 결과에 따라 표 {tab:nmm}의 비수지 표지를 아바타 얼굴과 고개에 덧입힌다. 한국수어 표지는 국립국어원 『한국수어 문법』[@NIKL2021]을 따랐다. 미국수어는 Lifeprint 문법 자료[@Lifeprint]에 따라 시간어를 문장 앞으로, 의문사를 문장 끝으로 옮기고 관사와 be동사를 생략한다.");
Tab("nmm", "문장 유형별 비수지 표지", ["문장 유형", "한국수어 (KSL)", "미국수어 (ASL)"], [
  ["평서", "고개 끄덕임", "—"],
  ["설명의문 (wh)", "눈썹 올림, 눈 크게", "미간 찌푸림 + 고개 앞으로 (4수어 이상이면 마지막 두 수어에만)"],
  ["판정의문 (예/아니오)", "눈썹 올림 + 턱 당김", "눈썹 올림 + 고개 앞으로"],
  ["부정", "고개 젓기, 손보다 0.4 s 먼저 시작", "고개 젓기, 부정어부터 그 절 끝까지만"],
  ["조건", "눈썹 올림 + 0.35 s 휴지", "눈썹 올림 + 고개 뒤로 + 휴지"],
  ["명령 / 청유 / 감탄", "동작 1.2배 / 고개 숙임 / 눈 크게·입 둥글게", "—"],
], [3.2, 5.6, 7.2]);
P("표지의 적용 범위도 규칙으로 정하였다. 예를 들어 \"We are not meeting today\"는 TODAY WE NOT MEETING으로 바뀌고, 고개 젓기는 부정어 NOT부터 절 끝까지인 NOT MEETING에만 얹힌다(그림 {fig:sentences}(b)). 의문 표정이 화난 얼굴로 보이는 문제[@Huenerfauth2011]를 피하기 위해 ASL 의문사 미간 찌푸림은 약하게 하고, 수어가 4개 이상인 긴 의문문에서는 마지막 두 수어에만 적용한다. 그림 {fig:nmm_channels}는 렌더러가 그리는 주요 비수지 채널이고, 그림 {fig:sentences}은 실제 문장이 수어로 재생되는 모습이다.");
Fig("fig2_nmm_channels.png", "SVG 렌더러의 비수지 채널 예시. 각 채널은 얼굴의 한 부분만 움직이며, 의미가 있을 때만 나타난다.", 16);
Fig("fig3_sentences.png", "문장 유형에 따른 수어 재생 예시(각 수어 구간의 가운데 프레임). (a) 의문사 미간 찌푸림, (b) 부정어 NOT부터 고개 젓기(머리 옆 파란 호), (c) 한국수어 설명의문의 눈썹 올림.", 12);
H2("3.6 농인용 안경 ④ 강도(강조) 표현과 렌더러");
P("강도 k는 두 가지 단서에서 추정한다. 첫째, 텍스트의 정도 부사이다. '엄청, 너무, 진짜, very, really' 등은 바로 다음 수어에 k=1.35를, '조금, 약간, a little' 등은 k=0.7을 적용하며, 겹쳐 쓰면 곱한다(범위 0.6~1.7). ASL에서 VERY가 강조 표현이 아니라는 근거[@Wilbur2012]에 따라 정도 부사 자체는 수어로 하지 않는다. 둘째, 목소리 운율이다. 단어별 소리 크기(90번째 백분위수), 음높이(F0 중앙값, 반음), 늘여 말한 정도(글자당 초)를 같은 문장 안에서 중앙값과 MAD로 표준화해 비교한다. 이때 문장이 끝으로 갈수록 소리가 작아지는 추세 때문에 첫 단어가 늘 강조로 잡히는 문제가 있어, Theil–Sen 기울기[@Sen1968]로 이 추세를 먼저 뺀다. 문장 끝 단어의 길어짐은 제외하고, 단어가 4개 이상일 때만 계산하며, 수어를 키우는 방향으로만 쓴다.");
P("수어 동작은 Move-Hold 모델[@Liddell1989]에 따라 '시작 멈춤 → 이동 → 끝 멈춤'으로 나누어 바꾼다. 손목 속도와 높이로 손을 든 구간을 찾고, 그 앞 40%와 뒤 40%에서 가장 느린 프레임을 각각 시작 멈춤과 끝 멈춤으로 정한다. ASL에서 강조할 때는 Aonuki[@Aonuki2019]의 측정에 따라 두 멈춤을 최대 0.22 s씩 늘이고, 두 멈춤 사이의 경로를 키우며, 이동 구간은 30% 길게(빨라지지 않게) 한다. 얼굴은 손이 출발할 때 입을 열고 미간을 찌푸리며 고개를 기울인다[@Wilbur2012]. 약화할 때는 경로를 줄이고 OO 입 모양을 쓴다. 한국수어는 문법서[@NIKL2021]에 따라 동작 크기와 길이를 키우고 양쪽 볼을 부풀리며, ASL의 멈춤 결과는 적용하지 않는다. 문장 마지막 수어는 끝 멈춤을 0.30 s 늘이고 손을 내리는 동작을 1.4배 느리게 한다[@Tyrone2010]. 그림 {fig:intensity}는 ASL 수어 HOT에 세 강도를 적용한 결과이다.");
Fig("fig4_intensity.png", "강도에 따른 ASL 수어 HOT의 변화. (a) 강조할수록 시작·끝 멈춤(평평한 구간)이 길어지고 전체 길이가 1.27 s → 1.49 s → 2.12 s로 늘어난다. (b) 약화는 OO 입 모양, 강조는 이동 시작과 함께 입이 열린다.", 16);
P("아바타는 자체 SVG 선화 렌더러로 그리며, 농인의 시선이 얼굴에 머문다는 근거[@Emmorey2009]에 따라 얼굴을 1.45배 확대하였다. 렌더링 시간은 프레임당 8.6 ms이다. 입 모양은 음절을 열림·둥긂·펴짐·닫힘 네 가지로 바꾸어 그린다[@Kipp2011]. 렌더러는 손·몸·얼굴의 세부 단계를 채널별로 바꿀 수 있고, 프레임마다 그린 도형 수와 잉크 비율로 화면의 복잡도를 잰다(그림 {fig:renderer}(a)). 같은 의문사 의문문도 한국수어는 눈썹을 올리고 미국수어는 미간을 찌푸리는 것처럼, 언어에 따라 다른 얼굴이 그려진다(그림 {fig:renderer}(b)). 손이 지나간 경로의 점선, 손이 다가올 때 손을 키우는 깊이 효과, 빠른 손이 멈출 때의 표시 같은 동작 증강도 구현했지만(그림 {fig:renderer}(c)), 효과의 근거가 없으므로 사용자 실험의 조건으로만 쓴다. 투명 디스플레이(검정 = 투명)를 위해 얼굴·몸은 초록, 손은 청록으로 그리는 네온 색 모드도 만들었다.");
Fig("fig14_renderer.png", "현재 렌더러의 표현 기능(HUD와 같은 사전·번역기·플레이어·렌더러로 생성). (a) 채널별 단순화 단계와 프레임별 복잡도(도형 수, 잉크 비율), (b) 같은 의문사 의문문의 한국수어(눈썹 올림)와 미국수어(미간 찌푸림) 얼굴, (c) 같은 프레임의 기본 표현과 동작 증강(궤적·깊이·임팩트·동작 1.3배).", 16);
H2("3.7 농인용 안경 ⑤ 화자 방향의 진동 전달");
P("농인은 안경 화면의 자막과 아바타를 보고 있으므로, 말하는 사람의 방향은 시선을 빼앗지 않는 촉각으로 알린다. 안경 다리마다 코인형 진동 모터(ERM, 지름 10 mm)를 하나씩 귀 앞에 두고(그림 {fig:proto}(b)), 노트북이 화자 방향 θ(0° 정면, 양수 오른쪽)에서 b = (1 + sin θ)/2를 구해 오른쪽 모터에 A√b, 왼쪽 모터에 A√(1 − b)의 세기를 보낸다(그림 {fig:proto}(c)). 에너지 모델[@Israr2011]을 머리를 가로질러 적용한 것으로, 두 세기의 제곱 합이 일정해 방향이 바뀌어도 전체 세기는 같다. 예를 들어 정면은 두 모터가 0.71씩, 오른쪽 30°는 0.87과 0.50, 오른쪽 90°는 오른쪽만 울린다. 모터가 두 개뿐이라 앞과 뒤는 같은 비율이 되므로, 뒤쪽(|θ| > 90°)의 새 화자는 두 번 짧게(60 ms씩), 앞쪽은 한 번(150 ms) 울려 구분한다. 진동이 무뎌지지 않도록 새 화자가 말을 시작할 때만 울리고, 같은 사람은 10 s 안에 다시 울리지 않는다. 안경은 새 명령이 없거나 연결이 끊기면 스스로 모터를 끈다. 각 다리 앞·뒤에 모터를 두 개씩 두어 다리 위의 팬텀 위치로 방향을 나타내는 방식도 구현해 두었다. 노트북 카메라로는 화각 안의 화자만 찾을 수 있으므로, 옆이나 뒤에서 말하는 사람을 위해 안경 다리 앞과 귀 쪽에 I2S 마이크(INMP441) 네 개를 두고(앞뒤 104 mm, 좌우 155 mm), 한 클럭으로 동시에 녹음한 32 kHz 신호를 노트북에 보내도록 하였다. 노트북은 1° 간격의 후보 방향마다 여섯 마이크 쌍의 GCC-PHAT 상관값을 그 방향의 도착 시간차에서 읽어 합하고(SRP-PHAT), 합이 가장 큰 방향을 고른다. 안경의 마이크 배치로 만든 합성 잡음 시뮬레이션에서는 정면, 오른쪽 60°, 뒤쪽 150°, 왼쪽 뒤 120°의 소리를 모두 그 방향으로 찾았다(그림 {fig:srp}). 세기 계산은 단위 테스트(모든 방향에서 제곱 합 = 1)로, 방향 추정은 합성 잡음 에뮬레이터로만 확인했으며, 실제 모터·마이크와 사람 대상 시험은 하지 않았다.");
Fig("fig15_srp.png", "마이크 4개 SRP-PHAT의 방향별 출력(정규화). 안경의 마이크 배치(앞뒤 104 mm, 좌우 155 mm)에 합성 잡음을 넣은 시뮬레이션이며, 머리 그림자와 잔향은 반영하지 않았다. 하드웨어 측정이 아니다.", 9);
H2("3.8 청인용 안경: 수어 인식");
P("청인용 안경은 농인이 한 수어를 글자로 보여 준다. 이를 위해 고립 수어(단어 하나씩) 인식기를 만들었다. 문장 단위의 연속 수어 인식이나 번역은 하지 않으며, 대신 실시간 분할로 단어를 이어서 보여 준다. 인식기는 먼저 대규모 공개 데이터가 있는 미국수어로 만들었고, 같은 구조로 한국수어 인식기의 기준선을 얻었다(아래). ASL Citizen[@Desai2023]에서 단어 100, 300, 500, 800개와 전체 2,731개(작은 세트가 큰 세트에 포함)의 영상 3,082개, 9,169개, 15,289개, 24,451개, 83,399개를 MediaPipe Holistic으로 추적하였다. 공식 분할을 그대로 써서 test 수어자 11명은 학습에 나오지 않는다. 입력은 15 fps의 프레임마다 어깨 중점과 어깨너비로 정규화한 상체 점 19개, 두 손의 위치와 모양(손목 기준, 손 크기로 나눔), 움직임(프레임 간 변화)이며, 비교 실험에서는 얼굴 블렌드셰이프 52개와 고개 각도를 더하였다. 왼손잡이 수어자는 좌우를 뒤집어 주로 쓰는 손이 항상 같은 채널에 오게 하였다. 모델은 64프레임으로 다시 샘플링한 입력을 4층 Transformer 인코더[@Vaswani2017](d=256)와 평균 풀링으로 분류하며, 회전·크기·이동·속도 변화와 손 지우기로 증강하였다. 검증 정확도가 가장 높은 체크포인트를 test에서 한 번만 평가하였다.");
P("대화 중에는 수어의 시작과 끝을 스스로 찾아야 한다. ASL Citizen 영상의 98%는 첫 프레임과 마지막 프레임에 손이 보이지 않았으므로, 손이 보이고 손목이 어깨선에서 어깨너비 1.3배보다 위에 있으면 수어가 시작된 것으로, 그런 손이 0.5 s 동안 없으면 끝난 것으로 보았다. 5프레임보다 짧거나 1순위 확률이 0.2보다 낮은 결과는 표시하지 않는다. 모델은 ONNX로 바꿔 CPU에서 수어 하나당 6 ms에 분류한다. 청인이 머리에 쓴 카메라는 흔들리므로, 어깨 기준 정규화를 영상 전체가 아니라 프레임마다 하는 선택 기능도 만들었다. 이 기능은 머리 흔들림이 만든 입력 오차를 어깨너비 0.047에서 0.015로 줄였고, 학습할 때 프레임마다 카메라 흔들림을 넣는 증강도 함께 쓸 수 있다. 청인용 안경의 카메라 받침은 마주 선 상대의 상체를 향하도록 10° 아래로 기울였다. 인식 결과는 청인용 안경뿐 아니라 농인용 안경 위쪽에도 작게 표시('내 수어 ▶ …')한다. 인식이 틀리면 농인이 바로 알아차리고 다시 수어할 수 있으므로, 인식 정확도의 한계를 대화 안에서 보완하는 확인 고리가 된다.");
P("한국수어 인식기는 AI-Hub 수어 영상[@AIHub]의 단어 키포인트(OpenPose)를 MediaPipe 형식으로 바꾸어 학습하고, 다른 수어자를 MediaPipe로 직접 추적한 공유마당 영상[@Gongu]으로만 검증·시험하였다. 즉 사용자는 처음 보는 사람이고, 학습 때와 실제 사용 때의 추적기도 다르다는 현실 조건이다. OpenPose는 2차원이므로 깊이 좌표는 학습과 실시간 모두 0으로 두었다. 학습 수어자 수의 영향을 보기 위해 AI-Hub 수어자(5방향 촬영)를 1, 4, 8, 16명으로 늘리고, 단어 수를 공유마당과 겹치는 300, 880개와 AI-Hub 전체 2,771개로 바꾼 12개 조건을 같은 설정(얼굴 채널 제외, 프레임별 보정, 키포인트 노이즈, 옆 각도 증강, 80 에포크)으로 학습하였다. 가장 큰 조건(16명, 2,771단어)의 학습 영상은 238,181개이다. 공유마당은 단어마다 영상이 하나뿐이어서 test 영상은 300단어 157개, 880단어 419개, 2,771단어 420개이다.");

// ============================================================ 4. 실험 방법
H1("4. 실험 방법");
P("설계 결정을 검증하기 위해 표 {tab:exp}의 실험을 두 안경의 기능별로 나누어 수행하였다. 모든 음성 실험은 같은 문장, 같은 소음 구간, 같은 SNR을 모든 조건에 똑같이 적용하였고, 부분집합은 고정된 난수 시드로 뽑았다. 음량은 −20 dBFS로 맞추었고, SNR은 음성 활성 구간의 RMS를 기준으로 계산하였다. 한국어는 문자 오류율(CER, 띄어쓰기·문장부호 제거), 영어는 단어 오류율(WER)로 평가하였고, 모든 오류율에는 말뭉치 단위 95% 부트스트랩 신뢰구간을 붙였다. 속도는 실시간 계수(RTF, 처리 시간 ÷ 음성 길이)로 나타냈다.");
Tab("exp", "실험 구성", ["실험", "목적", "데이터 (n)", "조건"], [
  ["**농인용 안경 (음성 → 자막·수어)**", "", "", ""],
  ["E1", "STT 엔진 비교", "Zeroth[@Zeroth] (20, 40), FLEURS[@FLEURS] ko/en (40), LibriSpeech[@LibriSpeech] (40)", "엔진 × 소음(DEMAND[@DEMAND] 회의실·카페) × SNR(깨끗함, 10, 5, 0 dB)"],
  ["E2", "소음 제거 효과", "Zeroth, FLEURS (40)", "없음 / GTCRN[@GTCRN] / DPDFNet2[@DPDFNet] / 제거음 30%·60% + 원음 혼합"],
  ["E3", "겹친 발화", "Zeroth, FLEURS (각 40쌍)", "겹침 0·25·50·100%, SIR 0 dB, 5개 시스템"],
  ["E4", "실시간 지연", "실제 마이크 발화 (26)", "SenseVoice, 한국어 8 + 영어 18 발화"],
  ["E5", "사전 커버리지", "테스트 문장 KSL 8, ASL 8", "수어로 표현된 토큰 비율"],
  ["E6", "한국어 억양 영어", "TTS 음성 + 발표자 음성", "SenseVoice vs Whisper small.en (정성)"],
  ["E7", "목소리 화자 인식", "Zeroth (10명), LibriSpeech (40명), 화자당 8발화", "CAM++ vs WeSpeaker[@WeSpeaker], 질의 2 s / 4 s / 전체, 회의 시뮬레이션"],
  ["**청인용 안경 (수어 → 텍스트)**", "", "", ""],
  ["E8", "수어 인식 (ASL)", "ASL Citizen test (1,231 ~ 32,941)", "단어 100 / 300 / 500 / 800 / 2,731개 × 얼굴 채널 유무, 흔들림 대응"],
  ["E9", "실시간 분할", "E8 test 영상 (600)", "프레임 단위 입력, 수어 사이 휴지"],
  ["E10", "안경 카메라 시점", "E8 test 영상 (600)", "저해상도, 거리, 머리 흔들림, 옆 각도 15°·30°"],
  ["E11", "한국수어 인식", "공유마당 test (157 / 419 / 420)", "AI-Hub 학습 수어자 1 / 4 / 8 / 16명 × 단어 300 / 880 / 2,771개"],
], [1.1, 2.6, 5.9, 6.4]);
P("E3에서는 서로 다른 화자의 두 발화를 정해진 비율만큼 겹쳐 같은 크기로 섞었다. 비교한 시스템은 (1) 분리 없이 한 줄 자막(none), (2) 쉼을 기준으로 턴을 나누는 방식(vad), (3) LibriMix[@LibriMix]로 학습된 Conv-TasNet[@ConvTasNet, Asteroid]으로 항상 두 화자를 분리하는 방식, (4) pyannote segmentation-3.0[@pyannote]이 겹침 확률 0.3 이상을 감지한 턴만 분리하는 방식(gated), (5) 두 발화를 따로 인식한 상한(oracle)이다. 지표는 화자별 자막의 최소 순열 CER(cpCER)이다. 단, vad와 gated에서 턴을 화자에게 배정할 때는 정답 라벨을 사용하였다. 실제 시스템에서는 이 배정을 카메라와 목소리 화자 판정이 맡는다고 가정한 것이다.");
P("E7에서는 화자마다 전체 길이 발화 하나를 등록하고, 나머지 발화를 2 s, 4 s, 전체 길이로 잘라 동일 오류율(EER)과 등록자 중 1순위 정답률을 쟀다. 회의 시뮬레이션에서는 Zeroth 10명 중 3명만 등록하고 1.5~4 s 발화 70개를 차례로 넣었다. E8~E11의 수어 인식 정확도에는 95% Wilson 신뢰구간[@Wilson1927]을 붙였다. E10은 청인이 쓴 안경의 카메라로 농인을 찍는 상황을 처음 보는 수어자의 영상으로 재현한 시뮬레이션이다. 영상을 320 px 너비와 JPEG 품질 40으로 낮추거나(안경 카메라 전송), 수어자를 화면 안에서 0.6배로 줄인 뒤(약 1.5 m 거리) 같은 설정으로 다시 추적하였다. 머리 흔들림은 키포인트에 느린 회전(표준편차 2°), 이동(화면의 2%), 확대(3%)를 프레임마다 더해 만들었고, 옆 각도는 3차원 키포인트를 몸의 세로축으로 돌려 만들었다.");

// ============================================================ 5. 결과
H1("5. 결과");
H2("5.1 농인용 안경: 음성 → 자막·수어");
H3("5.1.1 음성 인식 엔진 비교 (E1, E6)");
P("한국어(Zeroth, n=20)에서 SenseVoice는 모든 조건에서 가장 낮은 CER을 보였다(그림 {fig:stt_ko}, 표 {tab:stt}). 깨끗한 음성에서 1.9%로 Whisper small(11.3%)보다 낮았고, 회의 소음 0 dB에서는 22.4%로 Whisper small의 47.9%의 절반 이하였다. 처리 속도도 RTF 0.064로 Whisper small(깨끗한 음성 0.40, 0 dB 0.87)보다 약 6배 이상 빨랐다. 스트리밍 모델인 Zipformer는 깨끗한 음성에서도 CER 81.7%로 실용 수준에 이르지 못하였다. 표본을 40개로 늘린 측정에서도 SenseVoice의 CER은 Zeroth 깨끗함 1.9%, 회의 5 dB 8.7%, 회의 0 dB 23.4%, FLEURS 깨끗함 8.1%, 회의 0 dB 18.1%로 비슷한 경향을 보였다.");
Tab("stt", "한국어 STT 비교 (Zeroth, n=20, CER %, [95% 신뢰구간])", ["엔진", "깨끗함", "회의 0 dB", "카페 0 dB", "RTF"], [
  ["SenseVoice-Small", "**1.9** [0.9, 3.1]", "**22.4** [17.5, 28.8]", "**27.8** [20.0, 37.1]", "**0.064**"],
  ["Whisper small", "11.3 [6.9, 16.9]", "47.9 [40.2, 56.7]", "58.4 [47.9, 70.8]", "0.40–0.87"],
  ["Zipformer (스트리밍)", "81.7 [69.5, 91.3]", "87.8 [79.6, 94.0]", "95.8 [91.1, 98.9]", "0.20"],
], [4.0, 3.2, 3.4, 3.4, 2.0]);
Fig("fig5_stt_ko.png", "한국어 STT 엔진 비교(Zeroth, n=20). (a)(b) 소음 종류와 SNR에 따른 CER(오차 막대: 95% 신뢰구간), (c) 회의 0 dB의 정확도와 속도.", 15);
P("영어(n=40, 회의 소음)에서는 깨끗한 음성일 때 Whisper small.en이 가장 정확했지만(FLEURS-en WER 5.9%), 소음 0 dB에서는 SenseVoice가 가장 정확했다(FLEURS-en 29.3% vs 43.5%, LibriSpeech 15.7% vs 25.6%)(그림 {fig:stt_en}). 그러나 E6에서 한국어 억양으로 읽은 영어를 넣었을 때 SenseVoice는 아무것도 인식하지 못했고('.'만 출력), Whisper small.en은 거의 정확하게 인식했다. 미국 영어 음성은 두 엔진 모두 정확했다. 실제 발표자(한국어 화자)의 영어는 SenseVoice가 대체로 정확했다.");
Fig("fig6_stt_en.png", "영어 STT 엔진 비교(n=40, 회의 소음). 오차 막대는 95% 신뢰구간.", 14);
H3("5.1.2 소음 제거 (E2)");
P("소음 제거기를 STT 앞에 붙이면 오히려 오류가 늘었다(그림 {fig:denoise}). SenseVoice의 CER은 Zeroth 회의 0 dB에서 23.4%에서 GTCRN 적용 시 48.0%, DPDFNet2 적용 시 44.3%로 높아졌고, 카페 0 dB에서도 26.7%에서 48.3%와 46.3%로 높아졌다. FLEURS 회의 0 dB에서도 18.1%가 30.9%로 늘었다. 깨끗한 음성에서는 거의 차이가 없었다(Zeroth 1.9% → GTCRN 2.0%). 제거된 음성 30%와 원음 70%를 섞으면 오류 증가는 사라졌지만, 제거하지 않은 경우보다 뚜렷이 나아지지도 않았다(예: Zeroth 회의 0 dB 23.4% → 24.6~24.9%). 소음 제거에 드는 추가 RTF는 GTCRN 0.12, DPDFNet2 0.32였다.");
Fig("fig7_denoise.png", "소음 제거 방식에 따른 SenseVoice의 CER(0 dB, n=40, 오차 막대: 95% 신뢰구간).", 15.5);
H3("5.1.3 겹친 발화 (E3)");
P("분리하지 않고 한 줄로 인식하면 화자별 cpCER이 59~86%로 매우 높았다(표 {tab:overlap}, 그림 {fig:overlap}). 겹침이 없는 경우(0%)에도 85.6%인 이유는 두 사람의 말이 한 사람의 자막으로 합쳐지기 때문이다. 쉼 기준 턴 분할(vad)은 겹침이 없을 때 6.0%로 좋았지만, 겹침이 25%만 되어도 52.0%로 급격히 나빠졌다. 항상 분리하는 Conv-TasNet은 겹침 비율과 관계없이 23~29%를 유지했지만, 겹침이 없을 때도 29.4%로 손해를 보았다. 겹칠 때만 분리하는 gated 방식은 겹침이 없을 때 7.0%, 겹칠 때 23~27%로 두 방식의 장점을 모두 얻었다. 겹침 감지는 50% 겹침에서 F1 0.81(Zeroth)과 0.82(FLEURS)였고, 잘못 감지한 시간은 분당 2.6~2.7 s였다. 분리에 드는 RTF는 Conv-TasNet 약 0.50, gated 0.02~0.41이었다.");
Tab("overlap", "겹친 발화의 화자별 cpCER (%, SIR 0 dB, n=40쌍)", ["데이터", "시스템", "겹침 0%", "25%", "50%", "100%"], [
  ["Zeroth", "분리 없음", "85.6", "81.2", "74.9", "59.2"],
  ["", "쉼 기준 턴 분할", "**6.0**", "52.0", "55.1", "58.4"],
  ["", "Conv-TasNet 항상 분리", "29.4", "26.6", "28.4", "**22.8**"],
  ["", "gated (겹칠 때만 분리)", "7.0", "**23.4**", "**24.0**", "26.8"],
  ["", "따로 녹음 (상한)", "3.0", "", "", ""],
  ["FLEURS", "분리 없음", "86.2", "81.7", "74.6", "62.2"],
  ["", "쉼 기준 턴 분할", "**18.5**", "39.0", "48.8", "60.6"],
  ["", "Conv-TasNet 항상 분리", "29.2", "26.2", "22.4", "23.4"],
  ["", "gated (겹칠 때만 분리)", "18.9", "**22.8**", "**21.2**", "**21.7**"],
  ["", "따로 녹음 (상한)", "9.9", "", "", ""],
], [2.0, 5.0, 2.2, 2.2, 2.2, 2.2], "vad와 gated의 턴→화자 배정에는 정답 라벨을 사용하였다.");
Fig("fig8_overlap.png", "겹침 비율에 따른 화자별 cpCER. 점선은 두 발화를 따로 인식한 상한이다.", 14);
H3("5.1.4 목소리 화자 인식 (E7)");
P("CAM++는 2 s 질의에서도 EER 1.4%(Zeroth, LibriSpeech)와 1순위 정답률 98.9~100%를 보였고, 전체 길이 질의에서는 EER 0.0~0.4%였다. WeSpeaker ResNet34는 2 s 질의에서 EER 8.6~11.4%, 1순위 정답률 80.4~81.4%로 짧은 발화에서 크게 떨어졌다. 회의 시뮬레이션에서 등록 기준값 0.55, 미등록 묶음 기준값 0.45를 쓰면 등록자 정답률 0.90, 미등록자를 다른 사람의 이름으로 잘못 부른 비율 0.00, 미등록 묶음의 순도 1.00이었고, 실제 미등록자 7명이 묶음 8개로 나뉘었다. 기준값을 0.40으로 낮추면 미등록자의 61%가 등록자의 이름으로 잘못 표시되었다. 임베딩 계산은 발화 하나당 약 0.3 s였으며 STT와 동시에 진행된다.");
H3("5.1.5 실시간 지연 (E4)");
P("실제 마이크 발화 26개(SenseVoice)에서 발화가 끝난 뒤 자막이 나타나기까지의 시간은 중앙값 0.39 s(범위 0.19~0.77 s)였고, STT의 RTF 중앙값은 0.17이었다(그림 {fig:latency}). 수어가 시작되기까지의 시간은 수어가 생성된 24개 발화에서 중앙값 0.55 s였다. 두 발화는 2.10 s와 9.74 s로 길었는데, 앞 문장의 수어가 아직 재생 중이어서 대기열에서 기다린 경우이다. 같은 날 Whisper small.en의 자막 지연은 7~10 s였으나, 이때는 다른 추출 작업이 CPU 3코어를 쓰고 있어 공정한 비교가 아니므로 결과에서 제외하였다.");
Fig("fig9_latency.png", "실제 발화의 지연(SenseVoice, Intel i7-7820HQ CPU). 세로 막대는 중앙값이다.", 13);
H3("5.1.6 사전 커버리지와 강도 기능 (E5)");
P("한국수어 테스트 문장 8개는 처음에 19개 토큰 중 5개만 수어로 표현되었으나, 동의어 처리와 문장 표현 조정 후 26개 토큰이 모두 수어로 표현되었다. '회의, 보고서, 점심, 준비, 같이, 정말'은 AI-Hub 데이터에 없었고, 이 중 회의·보고서·준비·정말·같이는 공유마당 데이터를 추가해 확보하였다. 미국수어 테스트 문장 8개는 32개 토큰이 모두 수어로 표현되었다. 강도 기능은 단위 테스트로 확인하였다. ASL 수어 HOT의 재생 길이는 약화 1.27 s, 보통 1.49 s, 강조 2.12 s였다(그림 {fig:intensity}). 목소리 강조 추정은 한 단어만 4배 크게 만든 합성 음성에서 그 단어만 강조로 잡았고, 단어마다 2 dB씩 작아지는 하강 추세만 있는 음성에서는 어떤 단어도 강조로 잡지 않았다.");
H2("5.2 청인용 안경: 수어 → 텍스트 (E8~E11)");
P("처음 보는 수어자 11명에 대한 test 1순위 정확도는 얼굴 채널을 뺀 모델에서 100단어 84.2%[82.0, 86.1], 300단어 82.4%[81.1, 83.6], 500단어 80.8%[79.8, 81.8]였고, 5순위 정확도는 94.0~95.9%였다(그림 {fig:recog}(a)). 어휘를 5배 늘려도 1순위 정확도는 3.4%p만 떨어졌고, 800단어에서는 76.1%[75.2, 76.9], 전체 2,731단어에서는 68.9%[68.4, 69.4](5순위 88.8%)였다. 머리 카메라용 흔들림 증강과 프레임별 보정을 넣은 모델은 원래 시점에서 정확도가 떨어지지 않았다(500단어 81.1%, 81.5%, 800단어 76.3%). 얼굴 블렌드셰이프를 더한 모델은 검증 세트에서는 차이가 0.0~1.1%p였지만 test에서는 4.8~6.6%p 낮았다(500단어 74.2%). 학습 시간은 Colab GPU에서 2~10분이었다. 500단어 모델로 test 영상 600개를 실시간처럼 넣었을 때(E9), 영상 전체를 한 번에 분류한 78.8%와 비슷한 79.0%가 정답이었고, 표시된 결과 중 84.5%가 정답이었으며, 6.5%는 결과가 나오지 않았고 2.3%는 결과가 두 개 이상 나왔다.");
P("안경 카메라 시점 시뮬레이션(E10)에서 원본의 1순위 정확도는 82.3%였다(그림 {fig:recog}(b)). 320 px 저해상도와 0.6배 거리는 각각 2.2%p만 낮추었고, 둘을 합쳐도 75.3%였다. 반면 머리 흔들림은 67.5%(−14.8%p), 옆 15°는 50.0%(−32.3%p), 옆 30°는 13.2%로 크게 떨어졌다. 저해상도, 거리, 흔들림을 모두 합친 현실적인 최악 조건은 42.2%였다. 손이 검출된 프레임의 비율은 모든 조건에서 42~45%로 거의 같았다.");
Fig("fig10_recog.png", "수어 인식 정확도(처음 보는 수어자). (a) 어휘 수와 얼굴 채널에 따른 1순위(실선, 오차 막대: 95% Wilson 구간)와 5순위(점선) 정확도, (b) 청인 안경 카메라 시점을 재현한 조건별 1순위 정확도(500단어, 얼굴 제외 모델).", 16);
P("한국수어 인식(E11)에서는 학습 수어자가 많을수록 처음 보는 공유마당 수어자에 대한 정확도가 올랐다(그림 {fig:ksl}). 2,771단어에서 학습 수어자 1, 4, 8, 16명의 1순위 정확도는 25.7%, 35.2%, 37.6%, 41.9%[37.3, 46.7]였고, 5순위는 37.1%에서 52.9%로 올랐다. 300단어는 30.6%[23.9, 38.2]에서 43.3%[35.8, 51.1]로, 880단어는 34.4%에서 44.1%로 올랐다. 1명에서 4명으로 늘릴 때 가장 크게 올랐고, 그 뒤로는 완만했다. 16명 모델에서 단어 수를 880개에서 2,771개로 늘려도 1순위 정확도는 2.2%p만 떨어졌다. 무작위 추측은 300단어 0.33%, 2,771단어 0.04%이다. 손 검출은 원인이 아니었다. 모든 test 영상에서 주로 쓰는 손이 프레임의 30% 이상에서 잡혔다. test 수어자는 1명이고 단어마다 영상이 하나이므로 신뢰구간이 넓다(±5~8%p).");
Fig("fig12_ksl.png", "한국수어 인식 정확도와 학습 수어자 수. 학습은 AI-Hub 수어자(OpenPose 키포인트), 시험은 학습에 없던 공유마당 수어자(MediaPipe 추적)이다. 실선은 1순위, 점선은 5순위, 오차 막대는 95% Wilson 구간이다.", 12);

// ============================================================ 6. 논의
H1("6. 논의");
H2("6.1 결과의 해석");
P("본 시스템의 핵심은 두 사람이 각자 자기가 이해하는 형태로 상대의 말을 받는다는 점이다. 농인은 청인의 말을 자막과 수어로, 청인은 농인의 수어를 글자로 받는다. 두 사람 모두 상대의 얼굴을 보면서 화면을 읽을 수 있도록, 상이 대화 거리(1.5 m)에 맺히는 하프 미러 광학 모듈을 설계하였다. 다만 현재 시제품은 렌즈 없는 LCD를 눈 앞 12 cm에 둔 형태여서 한쪽 눈의 시야 일부를 가리며, 이 거리가 필요하다는 점 자체가 광학 모듈이 필요한 이유를 보여 준다. 또 좁은 화면은 언어 정보(자막·수어)에 쓰고, 공간 정보(화자 방향)는 진동으로 나누어 보내도록 설계하였다. 또 계산을 노트북 한 대에 모으고 안경은 표시와 촬영만 하게 나누었기 때문에, 안경에는 저가의 ESP32-S3만 있으면 된다. 표 {tab:compare}에서 보듯 기존 착용형 연구는 한 방향이거나 농인 한 사람만 안경을 썼고, 양방향인 경우에도 사람 통역사나 휴대폰 화면에 의존하였다. 본 시스템은 두 사람 모두에게 상대의 얼굴을 보며 읽을 수 있는 화면을 주고, 통역사 없이 노트북 한 대로 두 방향을 처리한다는 점에서 이 공백을 겨냥한다. 아래의 실험 결과는 각 안경의 기능이 이 구조 안에서 실시간으로 쓸 만한지를 보여 준다.");
P("SenseVoice는 한국어에서 정확도와 속도가 모두 가장 좋았다. RTF 0.06은 같은 CPU에서 다른 작업(화자 추적, 렌더링)을 함께 돌릴 여유가 크다는 뜻이고, 이는 향후 안경형 기기처럼 전력이 제한된 환경에 유리하다. 반면 영어 엔진은 원어민 벤치마크만으로 고를 수 없었다. 소음 조건에서는 SenseVoice가 더 정확했지만 한국어 억양 영어를 인식하지 못했으므로, 사용자 환경의 억양까지 고려해 Whisper small.en을 영어 기본값으로 정하였다.");
P("소음 제거기가 STT를 오히려 나쁘게 만든 것은 직관과 다른 결과이다. 소음 제거 과정에서 생기는 음성 왜곡이 인식기에 낯선 입력이 되고, 최신 STT는 대규모 데이터로 학습되어 이미 소음에 어느 정도 강하기 때문으로 추정된다. 원음을 섞으면 손해가 사라진다는 결과는 이 추정과 맞지만, 원인을 확정하려면 추가 실험이 필요하다. 실용적으로는 소음 제거를 쓰지 않는 것이 계산량과 정확도 모두에서 낫다.");
P("겹친 발화 실험은 인터뷰에서 나온 요구(여러 사람이 동시에 말할 때의 실패)에 직접 답한다. 항상 분리하면 겹침이 없는 대부분의 시간에 손해를 보고, 분리하지 않으면 겹칠 때 실패한다. 겹침을 감지했을 때만 분리하는 gated 방식은 두 상황 모두에서 낮은 오류를 보였고 평균 계산량도 적어 농인용 안경에 적합하다. 인터뷰의 또 다른 요구였던 화자 표시에 대해서는, 2 s의 짧은 발화로도 CAM++가 화자를 거의 틀리지 않았고, 기준값을 보수적으로 정하면 모르는 사람을 다른 사람의 이름으로 부르는 오류를 없앨 수 있었다. 회의에서는 낯선 사람을 아는 사람으로 잘못 표시하는 것이 묶음이 하나 더 생기는 것보다 해롭다고 보아 이 기준값을 택하였다.");
P("수어 인식에서 얼굴 채널을 빼면 처음 보는 수어자에게 더 정확했다. 검증 세트에서는 차이가 거의 없었으므로, 얼굴 블렌드셰이프가 학습 수어자 개개인의 표정 습관을 외우게 만든 것으로 추정된다. 이는 비수지 표현이 중요하다는 2장의 연구와 모순되는 것이 아니라, 고립 단어 인식에서는 손의 정보가 대부분을 결정하고 표정 특징은 수어자가 52명뿐인 데이터에서 일반화되기 어렵다는 뜻으로 해석된다. 안경 카메라 시뮬레이션은 설계 방향을 알려 준다. 해상도와 거리는 거의 문제가 되지 않았으므로 저가의 VGA 카메라(ESP32-CAM)로도 충분하지만, 각도와 흔들림이 정확도를 크게 낮추었다. 농인 본인의 1인칭 카메라를 쓰는 SignGlass[@Cai2025]도 머리 흔들림을 다루는 모듈을 따로 두었다는 점에서, 흔들림은 머리에 쓴 카메라로 수어를 인식할 때 공통된 문제로 보인다. 손 검출 비율이 그대로였으므로, 손을 놓친 것이 아니라 좌표가 학습 때와 달라진 것이 원인이다. 따라서 청인용 안경을 쓴 사람은 농인을 정면으로 보아야 하고, 카메라는 상대를 향하도록 약간 아래로 기울이며, 프레임마다 어깨를 기준으로 좌표를 맞추는 보정이 필요하다. 이처럼 시뮬레이션 결과는 청인용 안경의 카메라를 어떻게 달아야 하는지에 대한 설계 근거가 되었다. 또 인식 결과를 농인용 안경에도 보여 주므로, 인식이 틀렸을 때 농인이 바로 알고 다시 수어할 수 있다.");
P("한국수어 인식은 학습 수어자 수를 늘릴수록 정확해졌으므로, 수어자 다양성이 주요 병목임을 보여 준다. 1명과 16명의 신뢰구간은 겹치지 않지만, 8명과 16명의 작은 차이(300단어 +0.6%p)는 오차 범위 안이다. 그래도 16명 모델(41.9~44.1%)은 같은 모델 구조의 ASL(500단어 80.8%)보다 크게 낮다. ASL의 시험은 같은 데이터셋 안의 다른 수어자인 반면, 한국수어의 시험은 데이터셋과 추적기가 모두 바뀌는 더 엄격한 조건이기 때문으로 해석된다. 16명 모델의 5순위 정확도도 53~57%에 그쳐 틀린 단어의 다수는 후보 5개 안에도 정답이 없었는데, 같은 단어라도 두 데이터셋이 다른 수어 동작을 쓰기 때문일 수 있다(영상으로 확인하지 않은 가설). 인식이 완벽하지 않은 동안에는, 인식 결과를 농인에게도 보여 주는 확인 고리가 오류를 대화 안에서 바로잡게 해 준다.");
P("진동은 시선을 화면에 둔 채로 방향을 알릴 수 있지만, 모터가 두 개이므로 좌우만 연속적으로 나타내고 앞뒤는 리듬으로만 구분한다. 같은 쪽의 앞과 뒤(예: 오른쪽 45°와 135°)는 세기로 구분되지 않는다. 또 머리 양옆처럼 멀리 떨어진 두 부위 사이에서는 팬텀 센세이션을 기대하기 어려우므로, 좌우 세기 비율이 방향으로 읽히는지와 다리 위 팬텀(모터 4개)이 더 정확한지는 사람 대상 실험으로 확인해야 한다. 팬텀 센세이션과 에너지 모델 자체는 기존 연구이며, 본 연구의 기여는 이를 화자 방향 추정과 묶어 모터 수와 핀 수가 제한된 안경에 맞게 나타낸 설계이다.");
H2("6.2 한계");
Bul("① **안경 하드웨어의 착용 시험을 아직 하지 않았다.** 현재 시제품은 렌즈 없는 불투명 LCD를 눈 앞 12 cm에 두어 오른쪽 눈 시야의 약 13°를 가리고 앞으로 튀어나온다. 투명하게 겹쳐 보이는 광학 모듈은 설계만 했으며 광학 값은 얇은 렌즈 근사이다. 부품 출력·조립, 펌웨어의 실제 동작, 밝기·무게·배터리 시간, 무선 전송 지연, 실제 안경 카메라 영상에서의 인식 정확도, 두 사람이 안경을 쓰고 실제로 대화하는 시험은 진행 중이다.");
Bul("② **사용자 평가가 없다.** 농인과 청인이 이 시스템으로 대화했을 때의 이해도와 편의성, 아바타의 비수지·강도 표현과 동작 증강의 효과는 아직 검증하지 않았다. 비수지 표현과 동작 증강을 각각 켜고 끈 다섯 조건 비교 실험을 설계했으며, 고려대학교 HCI 연구실과 함께 참가자 모집 방법, IRB 문항, 평가 지표를 정하고 있다. 승인 전에는 사람 대상 데이터를 모으지 않는다.");
Bul("③ **청인용 안경의 수어 인식은 고립 단어만 다룬다.** 한국수어의 test 수어자는 1명이고 단어마다 영상이 하나뿐이며, 검증과 시험에 같은 수어자를 썼다. 시연 대화에 쓰는 일상 단어 51개 중 38개는 AI-Hub 단어 세트에 없다. 문장 속 연속 수어, 지문자, 비수지 문법은 인식하지 않는다. 신뢰구간은 영상을 독립으로 보고 계산했지만 ASL의 test 수어자는 11명뿐이다.");
Bul("④ **안경 카메라 실험은 시뮬레이션이다.** 특히 옆 각도는 MediaPipe의 거친 깊이값으로 키포인트를 돌린 것이라 손이 가려지는 변화가 반영되지 않아 실제보다 낙관적일 수 있다. 프레임별 보정 기능을 적용한 모델의 재평가도 아직 하지 않았다.");
Bul("⑤ **문법 규칙은 문헌에 근거하며 농인 모어 화자의 검토를 받지 않았다.** 특히 한국수어 강도 표현의 근거는 문법서의 짧은 서술뿐이고, 강도 멈춤 길이(0.22 s)와 이동 증가율(30%)은 추정값이다. 근거 논문들은 통계적 유의성만 제시했고, 효과 크기를 측정한 연구[@Aonuki2019]도 수어자 1명이다.");
Bul("⑥ **음성 실험의 표본이 작고 일부 가정이 있다.** STT 표본은 조건당 20~40개로 신뢰구간이 넓고, 억양 비교는 TTS 기반의 정성 결과이다. 겹침 실험의 화자 배정에는 정답 라벨을 썼다.");
Bul("⑦ **사전이 여러 출처의 수어자를 섞어 쓴다.** 수어자마다 스타일이 달라 문장 안에서 동작이 고르지 않을 수 있다. 또한 ASL Citizen은 연구용(재배포 금지), AI-Hub는 승인 조건 내 사용, 공유마당은 CC BY 조건으로 사용하였다.");
Bul("⑧ **진동과 마이크 방향 추정은 구현만 되었다.** 실제 모터와 사람으로는 시험하지 않았고, 방향 추정은 머리 그림자를 무시한 모델을 합성 잡음 에뮬레이터로만 확인하였다. 진동 패턴에 쓰는 각성도는 소리 크기와 강조에서 계산한 임시 규칙이며, 감정을 분류하는 모델은 없다.");

// ============================================================ 7. 결론
H1("7. 결론 및 향후 연구");
P("본 연구는 농인과 청인이 서로 다른 기능의 안경을 쓰고 대화하는 양방향 소통 시스템 VOVI를 개발하였다. 농인용 안경은 청인의 말을 화자별 자막과 한국수어·미국수어 아바타로 보여 주고, 청인용 안경은 카메라로 농인의 수어를 인식해 글자로 보여 주며, GPU 없는 노트북 한 대가 두 안경을 함께 다룬다. 농인용 안경의 기능은 같은 조건의 벤치마크로 결정하였다. STT 엔진(한국어 SenseVoice, 영어 Whisper small.en), 소음 처리(제거기 미사용), 겹친 발화 처리(겹칠 때만 분리), 목소리 화자 인식(CAM++)을 수치에 근거해 골랐고, 실제 발화에서 자막은 0.39 s, 수어는 0.55 s(중앙값) 만에 시작되었다. 수어 아바타에는 수어 언어학의 측정 결과를 비수지 표지와 강도 표현 규칙으로 옮겨 담았다. 청인용 안경의 고립 수어 인식은 처음 보는 수어자의 미국수어 500단어에서 80.8%였고, 한국수어는 학습 수어자를 1명에서 16명으로 늘리자 2,771단어에서 25.7%에서 41.9%로 올랐으며, 안경 카메라 시점 시뮬레이션으로 카메라의 방향과 흔들림 보정이 중요하다는 설계 근거를 얻었다. 시제품은 시판 보안경에 LCD를 단 형태로 만들었고, 상이 대화 거리에 맺히는 광학 모듈은 광학 계산에 근거해 설계하였다. 또 화자 방향을 안경 다리의 진동 모터 두 개로 알리는 방법과 마이크 네 개의 방향 추정을 구현하였다.");
P("향후에는 다음을 진행할 계획이다. 첫째, 두 안경을 조립해 화면·영상 전송 지연과 실제 안경 카메라 영상에서의 인식 정확도를 재고, 두 사람이 안경을 쓰고 대화하는 시험을 한다. 이어 광학 모듈을 제작해 투명한 1.5 m 가상 화면을 만든다. 둘째, 일상 대화 단어를 보강한 한국수어 인식 모델을 학습하고, 연속 수어 인식으로 넓힌다. 셋째, 마이크 방향 추정의 각도 오차를 스피커로 실측하고, 진동으로 방향을 알 수 있는지 사람 대상 실험으로 확인한다. 넷째, 프레임별 보정과 흔들림 증강을 적용한 인식 모델을 다시 평가하고, 실제 안경 카메라 영상으로 검증한다. 다섯째, 착용자 본인의 목소리 제외, 회의 결정 사항 요약, 한국어·영어 자동 전환을 추가한다. 마지막으로 IRB 승인 후 농인과 청인이 함께 참여하는 사용자 평가(아바타 표현의 다섯 조건 비교, 대화의 이해도와 안경의 사용성)를 진행할 것이다.");

// ============================================================ 참고문헌
H1("참고문헌");
order.forEach((k, i) => mdPush(`[${i + 1}] ` + mdInline(REFS[k]), ""));
order.forEach((k, i) => children.push(new Paragraph({
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 40, line: 250 }, indent: { left: 400, hanging: 400 },
  children: runs(`[${i + 1}] ${REFS[k]}`, { size: 16 }),
})));
const unused = Object.keys(REFS).filter(k => !order.includes(k));
if (unused.length) console.log("not cited:", unused.join(", "));

// ------------------------------------------------------------ document
const doc = new Document({
  styles: { default: { document: { run: { font: { ascii: BT, eastAsia: BT, hAnsi: BT }, size: BODY } } } },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 },
      margin: { top: 1588, bottom: 1134, left: 1134, right: 1134, header: 851, footer: 850 } } },
    headers: { default: new Header({ children: [new Paragraph({ children: [new TextRun({ text: "KSEF National(국내분야)", bold: true, size: 16,
      font: { ascii: "HY신명조", eastAsia: "HY신명조", hAnsi: "굴림" } })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: C, children: [new TextRun({ children: ["- ", PageNumber.CURRENT, " -"], size: 18 })] })] }) },
    children,
  }],
});
mdFlushTitle();
const mdOut = path.join(ROOT, "paper", "VoVi_KSEF_논문.md");
fs.writeFileSync(mdOut, ["<!-- paper/build_paper.js가 docx와 함께 생성하는 파일입니다. 직접 고치지 말고 build_paper.js를 고친 뒤 다시 실행하세요. -->",
  "<!-- 노란 형광(<mark>)은 저자 확인이 필요한 부분입니다. -->", "", "*KSEF National(국내분야)*", "", ...md].join("\n").replace(/\n{3,}/g, "\n\n"));
console.log("wrote", mdOut);
const out = path.join(ROOT, "paper", "VoVi_KSEF_논문.docx");
Packer.toBuffer(doc).then(b => {
  fs.writeFileSync(out, b);
  const strip = s => s.replace(/\[@[^\]]+\]/g, "").replace(/==|\*\*/g, "");
  console.log("wrote", out);
  console.log("요약 글자 수(공백 포함):", strip(YOYAK).length, " Abstract 단어 수:", ABS.split(/\s+/).length,
              " 그림:", figN, " 표:", tabN, " 참고문헌:", order.length);
});
