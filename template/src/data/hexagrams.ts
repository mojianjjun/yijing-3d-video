// 六十四卦：文王卦序。lines 从初爻到上爻，1 = 阳，0 = 阴。卦辞为繁体（公版）。
export type Hexagram = {
  num: number;
  name: string; // 繁体卦名（屏显用）
  simplified: string; // 简体卦名
  title: string; // 全名，如 乾為天
  lines: (0 | 1)[];
  guaci: string; // 卦辞
};

export const HEXAGRAMS: Hexagram[] = [
  { num: 1, name: '乾', simplified: '乾', title: '乾為天', lines: [1, 1, 1, 1, 1, 1], guaci: '乾：元，亨，利，貞。' },
  { num: 2, name: '坤', simplified: '坤', title: '坤為地', lines: [0, 0, 0, 0, 0, 0], guaci: '坤：元亨，利牝馬之貞。君子有攸往，先迷後得主，利西南得朋，東北喪朋。安貞吉。' },
  { num: 3, name: '屯', simplified: '屯', title: '水雷屯', lines: [1, 0, 0, 0, 1, 0], guaci: '屯：元亨利貞，勿用有攸往，利建侯。' },
  { num: 4, name: '蒙', simplified: '蒙', title: '山水蒙', lines: [0, 1, 0, 0, 0, 1], guaci: '蒙：亨。匪我求童蒙，童蒙求我。初筮告，再三瀆，瀆則不告。利貞。' },
  { num: 5, name: '需', simplified: '需', title: '水天需', lines: [1, 1, 1, 0, 1, 0], guaci: '需：有孚，光亨，貞吉，利涉大川。' },
  { num: 6, name: '訟', simplified: '讼', title: '天水訟', lines: [0, 1, 0, 1, 1, 1], guaci: '訟：有孚，窒惕，中吉，終凶。利見大人，不利涉大川。' },
  { num: 7, name: '師', simplified: '师', title: '地水師', lines: [0, 1, 0, 0, 0, 0], guaci: '師：貞，丈人吉，无咎。' },
  { num: 8, name: '比', simplified: '比', title: '水地比', lines: [0, 0, 0, 0, 1, 0], guaci: '比：吉。原筮元永貞，无咎。不寧方來，後夫凶。' },
  { num: 9, name: '小畜', simplified: '小畜', title: '風天小畜', lines: [1, 1, 1, 0, 1, 1], guaci: '小畜：亨。密雲不雨，自我西郊。' },
  { num: 10, name: '履', simplified: '履', title: '天澤履', lines: [1, 1, 0, 1, 1, 1], guaci: '履：履虎尾，不咥人，亨。' },
  { num: 11, name: '泰', simplified: '泰', title: '地天泰', lines: [1, 1, 1, 0, 0, 0], guaci: '泰：小往大來，吉亨。' },
  { num: 12, name: '否', simplified: '否', title: '天地否', lines: [0, 0, 0, 1, 1, 1], guaci: '否：否之匪人，不利君子貞，大往小來。' },
  { num: 13, name: '同人', simplified: '同人', title: '天火同人', lines: [1, 0, 1, 1, 1, 1], guaci: '同人：同人于野，亨。利涉大川，利君子貞。' },
  { num: 14, name: '大有', simplified: '大有', title: '火天大有', lines: [1, 1, 1, 1, 0, 1], guaci: '大有：元亨。' },
  { num: 15, name: '謙', simplified: '谦', title: '地山謙', lines: [0, 0, 1, 0, 0, 0], guaci: '謙：亨，君子有終。' },
  { num: 16, name: '豫', simplified: '豫', title: '雷地豫', lines: [0, 0, 0, 1, 0, 0], guaci: '豫：利建侯行師。' },
  { num: 17, name: '隨', simplified: '随', title: '澤雷隨', lines: [1, 0, 0, 1, 1, 0], guaci: '隨：元亨利貞，无咎。' },
  { num: 18, name: '蠱', simplified: '蛊', title: '山風蠱', lines: [0, 1, 1, 0, 0, 1], guaci: '蠱：元亨，利涉大川。先甲三日，後甲三日。' },
  { num: 19, name: '臨', simplified: '临', title: '地澤臨', lines: [1, 1, 0, 0, 0, 0], guaci: '臨：元亨利貞。至于八月有凶。' },
  { num: 20, name: '觀', simplified: '观', title: '風地觀', lines: [0, 0, 0, 0, 1, 1], guaci: '觀：盥而不薦，有孚顒若。' },
  { num: 21, name: '噬嗑', simplified: '噬嗑', title: '火雷噬嗑', lines: [1, 0, 0, 1, 0, 1], guaci: '噬嗑：亨。利用獄。' },
  { num: 22, name: '賁', simplified: '贲', title: '山火賁', lines: [1, 0, 1, 0, 0, 1], guaci: '賁：亨。小利有攸往。' },
  { num: 23, name: '剝', simplified: '剥', title: '山地剝', lines: [0, 0, 0, 0, 0, 1], guaci: '剝：不利有攸往。' },
  { num: 24, name: '復', simplified: '复', title: '地雷復', lines: [1, 0, 0, 0, 0, 0], guaci: '復：亨。出入无疾，朋來无咎。反復其道，七日來復。利有攸往。' },
  { num: 25, name: '無妄', simplified: '无妄', title: '天雷無妄', lines: [1, 0, 0, 1, 1, 1], guaci: '無妄：元亨利貞。其匪正有眚，不利有攸往。' },
  { num: 26, name: '大畜', simplified: '大畜', title: '山天大畜', lines: [1, 1, 1, 0, 0, 1], guaci: '大畜：利貞，不家食吉，利涉大川。' },
  { num: 27, name: '頤', simplified: '颐', title: '山雷頤', lines: [1, 0, 0, 0, 0, 1], guaci: '頤：貞吉。觀頤，自求口實。' },
  { num: 28, name: '大過', simplified: '大过', title: '澤風大過', lines: [0, 1, 1, 1, 1, 0], guaci: '大過：棟橈，利有攸往，亨。' },
  { num: 29, name: '坎', simplified: '坎', title: '坎為水', lines: [0, 1, 0, 0, 1, 0], guaci: '坎：習坎，有孚，維心亨，行有尚。' },
  { num: 30, name: '離', simplified: '离', title: '離為火', lines: [1, 0, 1, 1, 0, 1], guaci: '離：利貞，亨。畜牝牛，吉。' },
  { num: 31, name: '咸', simplified: '咸', title: '澤山咸', lines: [0, 0, 1, 1, 1, 0], guaci: '咸：亨，利貞，取女吉。' },
  { num: 32, name: '恆', simplified: '恒', title: '雷風恆', lines: [0, 1, 1, 1, 0, 0], guaci: '恆：亨，无咎，利貞，利有攸往。' },
  { num: 33, name: '遯', simplified: '遁', title: '天山遯', lines: [0, 0, 1, 1, 1, 1], guaci: '遯：亨，小利貞。' },
  { num: 34, name: '大壯', simplified: '大壮', title: '雷天大壯', lines: [1, 1, 1, 1, 0, 0], guaci: '大壯：利貞。' },
  { num: 35, name: '晉', simplified: '晋', title: '火地晉', lines: [0, 0, 0, 1, 0, 1], guaci: '晉：康侯用錫馬蕃庶，晝日三接。' },
  { num: 36, name: '明夷', simplified: '明夷', title: '地火明夷', lines: [1, 0, 1, 0, 0, 0], guaci: '明夷：利艱貞。' },
  { num: 37, name: '家人', simplified: '家人', title: '風火家人', lines: [1, 0, 1, 0, 1, 1], guaci: '家人：利女貞。' },
  { num: 38, name: '睽', simplified: '睽', title: '火澤睽', lines: [1, 1, 0, 1, 0, 1], guaci: '睽：小事吉。' },
  { num: 39, name: '蹇', simplified: '蹇', title: '水山蹇', lines: [0, 0, 1, 0, 1, 0], guaci: '蹇：利西南，不利東北；利見大人，貞吉。' },
  { num: 40, name: '解', simplified: '解', title: '雷水解', lines: [0, 1, 0, 1, 0, 0], guaci: '解：利西南，无所往，其來復吉。有攸往，夙吉。' },
  { num: 41, name: '損', simplified: '损', title: '山澤損', lines: [1, 1, 0, 0, 0, 1], guaci: '損：有孚，元吉，无咎，可貞，利有攸往。曷之用，二簋可用享。' },
  { num: 42, name: '益', simplified: '益', title: '風雷益', lines: [1, 0, 0, 0, 1, 1], guaci: '益：利有攸往，利涉大川。' },
  { num: 43, name: '夬', simplified: '夬', title: '澤天夬', lines: [1, 1, 1, 1, 1, 0], guaci: '夬：揚于王庭，孚號，有厲，告自邑，不利即戎，利有攸往。' },
  { num: 44, name: '姤', simplified: '姤', title: '天風姤', lines: [0, 1, 1, 1, 1, 1], guaci: '姤：女壯，勿用取女。' },
  { num: 45, name: '萃', simplified: '萃', title: '澤地萃', lines: [0, 0, 0, 1, 1, 0], guaci: '萃：亨。王假有廟，利見大人，亨，利貞。用大牲吉，利有攸往。' },
  { num: 46, name: '升', simplified: '升', title: '地風升', lines: [0, 1, 1, 0, 0, 0], guaci: '升：元亨，用見大人，勿恤，南征吉。' },
  { num: 47, name: '困', simplified: '困', title: '澤水困', lines: [0, 1, 0, 1, 1, 0], guaci: '困：亨，貞，大人吉，无咎，有言不信。' },
  { num: 48, name: '井', simplified: '井', title: '水風井', lines: [0, 1, 1, 0, 1, 0], guaci: '井：改邑不改井，无喪无得，往來井井。汔至，亦未繘井，羸其瓶，凶。' },
  { num: 49, name: '革', simplified: '革', title: '澤火革', lines: [1, 0, 1, 1, 1, 0], guaci: '革：巳日乃孚，元亨利貞，悔亡。' },
  { num: 50, name: '鼎', simplified: '鼎', title: '火風鼎', lines: [0, 1, 1, 1, 0, 1], guaci: '鼎：元吉，亨。' },
  { num: 51, name: '震', simplified: '震', title: '震為雷', lines: [1, 0, 0, 1, 0, 0], guaci: '震：亨。震來虩虩，笑言啞啞。震驚百里，不喪匕鬯。' },
  { num: 52, name: '艮', simplified: '艮', title: '艮為山', lines: [0, 0, 1, 0, 0, 1], guaci: '艮：艮其背，不獲其身；行其庭，不見其人，无咎。' },
  { num: 53, name: '漸', simplified: '渐', title: '風山漸', lines: [0, 0, 1, 0, 1, 1], guaci: '漸：女歸吉，利貞。' },
  { num: 54, name: '歸妹', simplified: '归妹', title: '雷澤歸妹', lines: [1, 1, 0, 1, 0, 0], guaci: '歸妹：征凶，无攸利。' },
  { num: 55, name: '豐', simplified: '丰', title: '雷火豐', lines: [1, 0, 1, 1, 0, 0], guaci: '豐：亨，王假之，勿憂，宜日中。' },
  { num: 56, name: '旅', simplified: '旅', title: '火山旅', lines: [0, 0, 1, 1, 0, 1], guaci: '旅：小亨，旅貞吉。' },
  { num: 57, name: '巽', simplified: '巽', title: '巽為風', lines: [0, 1, 1, 0, 1, 1], guaci: '巽：小亨，利有攸往，利見大人。' },
  { num: 58, name: '兌', simplified: '兑', title: '兌為澤', lines: [1, 1, 0, 1, 1, 0], guaci: '兌：亨，利貞。' },
  { num: 59, name: '渙', simplified: '涣', title: '風水渙', lines: [0, 1, 0, 0, 1, 1], guaci: '渙：亨。王假有廟，利涉大川，利貞。' },
  { num: 60, name: '節', simplified: '节', title: '水澤節', lines: [1, 1, 0, 0, 1, 0], guaci: '節：亨。苦節不可貞。' },
  { num: 61, name: '中孚', simplified: '中孚', title: '風澤中孚', lines: [1, 1, 0, 0, 1, 1], guaci: '中孚：豚魚吉，利涉大川，利貞。' },
  { num: 62, name: '小過', simplified: '小过', title: '雷山小過', lines: [0, 0, 1, 1, 0, 0], guaci: '小過：亨，利貞，可小事，不可大事。飛鳥遺之音，不宜上，宜下，大吉。' },
  { num: 63, name: '既濟', simplified: '既济', title: '水火既濟', lines: [1, 0, 1, 0, 1, 0], guaci: '既濟：亨小，利貞，初吉終亂。' },
  { num: 64, name: '未濟', simplified: '未济', title: '火水未濟', lines: [0, 1, 0, 1, 0, 1], guaci: '未濟：亨。小狐汔濟，濡其尾，无攸利。' },
];

// 按卦序（1–64）或卦名（简/繁均可）取卦
export const getHexagram = (ref: number | string): Hexagram => {
  if (typeof ref === 'number') {
    const h = HEXAGRAMS[ref - 1];
    if (!h) throw new Error(`卦序超出范围: ${ref}`);
    return h;
  }
  const key = ref.replace(/卦$/, '');
  const h = HEXAGRAMS.find((x) => x.name === key || x.simplified === key || x.title === key || x.title.endsWith(key));
  if (!h) throw new Error(`未找到卦: ${ref}`);
  return h;
};
