"""Layer 1: Taiwan address numeral conversion, city normalization, parsing, normalization, key."""

class ParamError(ValueError):
    pass


def to_halfwidth(s: str) -> str:
    out = []
    for c in s:
        u = ord(c)
        if 0xFF01 <= u <= 0xFF5E:
            out.append(chr(u - 0xFEE0))
        elif c == "\u3000":
            out.append(" ")
        else:
            out.append(c)
    return "".join(out)


def digit_val(c: str):
    if "0" <= c <= "9":
        return ord(c) - ord("0")
    if "０" <= c <= "９":
        return ord(c) - ord("０")
    table = {
        "零": 0, "〇": 0, "○": 0, "Ｏ": 0, "o": 0, "O": 0,
        "一": 1, "壹": 1,
        "二": 2, "貳": 2, "兩": 2, "两": 2,
        "三": 3, "參": 3,
        "四": 4, "肆": 4,
        "五": 5, "伍": 5,
        "六": 6, "陸": 6,
        "七": 7, "柒": 7,
        "八": 8, "捌": 8,
        "九": 9, "玖": 9,
    }
    return table.get(c)


def is_numeral_char(c: str) -> bool:
    return digit_val(c) is not None or c in "十拾百佰千仟萬万廿卅"


def _is_arabic_digit(c: str) -> bool:
    return ("0" <= c <= "9") or ("０" <= c <= "９")


def parse_nonneg(s: str) -> int:
    if s == "":
        raise ParamError("empty numeral")
    cs = list(s)
    if all(_is_arabic_digit(c) for c in cs):
        v = 0
        for c in cs:
            d = digit_val(c)
            v = v * 10 + d
            if v > 1_000_000_000:
                raise ParamError("numeral overflow")
        return v
    if not all(is_numeral_char(c) for c in cs):
        raise ParamError(f"invalid numeral: {s}")
    if any(_is_arabic_digit(c) for c in cs):
        raise ParamError(f"mixed Arabic and Chinese numerals are not supported: {s}")
    total = 0
    section = 0
    num = None
    last_unit = 10**18
    zero_seen = False
    for c in cs:
        d = digit_val(c)
        if d is not None:
            if d == 0:
                zero_seen = True
                num = 0
                continue
            if num is not None and num != 0:
                raise ParamError(f"invalid Chinese numeral: {s}")
            num = d
        else:
            if c in ("廿", "卅"):
                if num is not None:
                    raise ParamError(f"invalid Chinese numeral: {s}")
                section += 20 if c == "廿" else 30
                last_unit = 10
                num = None
            elif c in ("十", "拾"):
                section += (1 if num is None else num) * 10
                num = None
                last_unit = 10
            elif c in ("百", "佰"):
                if num is None or num == 0:
                    raise ParamError(f"invalid Chinese numeral: {s}")
                section += num * 100
                num = None
                last_unit = 100
            elif c in ("千", "仟"):
                if num is None or num == 0:
                    raise ParamError(f"invalid Chinese numeral: {s}")
                section += num * 1000
                num = None
                last_unit = 1000
            elif c in ("萬", "万"):
                g = section + (0 if num is None else num)
                if g == 0:
                    raise ParamError(f"invalid Chinese numeral: {s}")
                total += g * 10000
                section = 0
                num = None
                last_unit = 10**18
            else:
                raise ParamError(f"invalid Chinese numeral: {s}")
    if num is not None and num != 0:
        if (not zero_seen) and last_unit >= 100 and last_unit != 10**18:
            section += num * (last_unit // 10)
        else:
            section += num
    return total + section


def tw_cn_to_int(val: str) -> int:
    h = to_halfwidth(val)
    s = "".join(c for c in h if not c.isspace())
    for suf in ("樓", "楼", "F", "f"):
        if s.endswith(suf):
            s = s[: -len(suf)]
            break
    neg = False
    if s.startswith("地下"):
        neg = True
        s = s[2:]
    elif s.startswith("B") or s.startswith("b"):
        neg = True
        s = s[1:]
    elif s.startswith("-"):
        neg = True
        s = s[1:]
    if s == "":
        raise ParamError(f"invalid numeral: {val}")
    try:
        v = parse_nonneg(s)
    except ParamError as e:
        raise ParamError(f"{e} (input: {val})") from e
    if v > 2147483647:
        raise ParamError("numeral overflow")
    if neg:
        if v == 0:
            raise ParamError(f"invalid basement numeral: {val}")
        return -v
    return v


CN = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九"]


def below_10000(n: int, suppress_leading_one_ten: bool) -> str:
    d = [(1000, "千"), (100, "百"), (10, "十")]
    out = []
    rem = n
    pending_zero = False
    started = False
    for u, name in d:
        q = rem // u
        rem %= u
        if q > 0:
            if pending_zero and started:
                out.append("零")
            if not (u == 10 and q == 1 and not started and suppress_leading_one_ten):
                out.append(CN[q])
            out.append(name)
            started = True
            pending_zero = False
        elif started:
            pending_zero = True
    if rem > 0:
        if pending_zero and started:
            out.append("零")
        out.append(CN[rem])
    return "".join(out)


def nonneg_to_cn(n: int) -> str:
    if n == 0:
        return "零"
    wan = n // 10000
    rest = n % 10000
    out = []
    if wan > 0:
        out.append(below_10000(wan, True))
        out.append("萬")
        if rest > 0 and rest < 1000:
            out.append("零")
    if rest > 0:
        out.append(below_10000(rest, wan == 0))
    return "".join(out)


def tw_int_to_cn(v: int) -> str:
    if not (-99 <= v <= 99999):
        raise ParamError(f"value out of range -99..=99999: {v}")
    if v < 0:
        return "地下" + nonneg_to_cn(-v)
    return nonneg_to_cn(v)


CITY_ALIASES = [
    ("臺北市", "臺北市"), ("台北市", "臺北市"),
    ("新北市", "新北市"),
    ("臺北縣", "新北市"), ("台北縣", "新北市"),
    ("桃園市", "桃園市"), ("桃園縣", "桃園市"),
    ("臺中市", "臺中市"), ("台中市", "臺中市"),
    ("臺中縣", "臺中市"), ("台中縣", "臺中市"),
    ("臺南市", "臺南市"), ("台南市", "臺南市"),
    ("臺南縣", "臺南市"), ("台南縣", "臺南市"),
    ("高雄市", "高雄市"), ("高雄縣", "高雄市"),
    ("基隆市", "基隆市"),
    ("新竹市", "新竹市"), ("新竹縣", "新竹縣"),
    ("苗栗縣", "苗栗縣"), ("彰化縣", "彰化縣"), ("南投縣", "南投縣"),
    ("雲林縣", "雲林縣"), ("嘉義市", "嘉義市"), ("嘉義縣", "嘉義縣"),
    ("屏東縣", "屏東縣"), ("宜蘭縣", "宜蘭縣"), ("花蓮縣", "花蓮縣"),
    ("臺東縣", "臺東縣"), ("台東縣", "臺東縣"),
    ("澎湖縣", "澎湖縣"), ("金門縣", "金門縣"), ("連江縣", "連江縣"),
    ("臺北", "臺北市"), ("台北", "臺北市"),
    ("新北", "新北市"), ("桃園", "桃園市"),
    ("臺中", "臺中市"), ("台中", "臺中市"),
    ("臺南", "臺南市"), ("台南", "臺南市"),
    ("高雄", "高雄市"), ("基隆", "基隆市"),
    ("苗栗", "苗栗縣"), ("彰化", "彰化縣"), ("南投", "南投縣"), ("雲林", "雲林縣"),
    ("屏東", "屏東縣"), ("宜蘭", "宜蘭縣"), ("花蓮", "花蓮縣"),
    ("臺東", "臺東縣"), ("台東", "臺東縣"),
    ("澎湖", "澎湖縣"), ("金門", "金門縣"), ("連江", "連江縣"),
]

OLD_COUNTY_CITY = [
    ("新北市", "板橋市", "板橋區"), ("新北市", "三重市", "三重區"), ("新北市", "中和市", "中和區"),
    ("新北市", "永和市", "永和區"), ("新北市", "新莊市", "新莊區"), ("新北市", "新店市", "新店區"),
    ("新北市", "樹林市", "樹林區"), ("新北市", "鶯歌鎮", "鶯歌區"), ("新北市", "三峽鎮", "三峽區"),
    ("新北市", "淡水鎮", "淡水區"), ("新北市", "汐止市", "汐止區"), ("新北市", "瑞芳鎮", "瑞芳區"),
    ("新北市", "土城市", "土城區"), ("新北市", "蘆洲市", "蘆洲區"), ("新北市", "五股鄉", "五股區"),
    ("新北市", "泰山鄉", "泰山區"), ("新北市", "林口鄉", "林口區"), ("新北市", "深坑鄉", "深坑區"),
    ("新北市", "石碇鄉", "石碇區"), ("新北市", "坪林鄉", "坪林區"), ("新北市", "三芝鄉", "三芝區"),
    ("新北市", "石門鄉", "石門區"), ("新北市", "八里鄉", "八里區"), ("新北市", "平溪鄉", "平溪區"),
    ("新北市", "雙溪鄉", "雙溪區"), ("新北市", "貢寮鄉", "貢寮區"), ("新北市", "金山鄉", "金山區"),
    ("新北市", "萬里鄉", "萬里區"), ("新北市", "烏來鄉", "烏來區"),
    ("桃園市", "桃園市", "桃園區"), ("桃園市", "中壢市", "中壢區"), ("桃園市", "平鎮市", "平鎮區"),
    ("桃園市", "八德市", "八德區"), ("桃園市", "楊梅市", "楊梅區"), ("桃園市", "大溪鎮", "大溪區"),
    ("桃園市", "蘆竹鄉", "蘆竹區"), ("桃園市", "大園鄉", "大園區"), ("桃園市", "龜山鄉", "龜山區"),
    ("桃園市", "龍潭鄉", "龍潭區"), ("桃園市", "新屋鄉", "新屋區"), ("桃園市", "觀音鄉", "觀音區"),
    ("桃園市", "復興鄉", "復興區"),
    ("臺中市", "豐原市", "豐原區"), ("臺中市", "大里市", "大里區"), ("臺中市", "太平市", "太平區"),
    ("臺中市", "東勢鎮", "東勢區"), ("臺中市", "大甲鎮", "大甲區"), ("臺中市", "清水鎮", "清水區"),
    ("臺中市", "沙鹿鎮", "沙鹿區"), ("臺中市", "梧棲鎮", "梧棲區"), ("臺中市", "后里鄉", "后里區"),
    ("臺中市", "神岡鄉", "神岡區"), ("臺中市", "潭子鄉", "潭子區"), ("臺中市", "大雅鄉", "大雅區"),
    ("臺中市", "新社鄉", "新社區"), ("臺中市", "石岡鄉", "石岡區"), ("臺中市", "外埔鄉", "外埔區"),
    ("臺中市", "大安鄉", "大安區"), ("臺中市", "烏日鄉", "烏日區"), ("臺中市", "大肚鄉", "大肚區"),
    ("臺中市", "龍井鄉", "龍井區"), ("臺中市", "霧峰鄉", "霧峰區"), ("臺中市", "和平鄉", "和平區"),
    ("臺南市", "新營市", "新營區"), ("臺南市", "永康市", "永康區"), ("臺南市", "鹽水鎮", "鹽水區"),
    ("臺南市", "白河鎮", "白河區"), ("臺南市", "麻豆鎮", "麻豆區"), ("臺南市", "佳里鎮", "佳里區"),
    ("臺南市", "新化鎮", "新化區"), ("臺南市", "善化鎮", "善化區"), ("臺南市", "學甲鎮", "學甲區"),
    ("臺南市", "柳營鄉", "柳營區"), ("臺南市", "後壁鄉", "後壁區"), ("臺南市", "東山鄉", "東山區"),
    ("臺南市", "下營鄉", "下營區"), ("臺南市", "六甲鄉", "六甲區"), ("臺南市", "官田鄉", "官田區"),
    ("臺南市", "大內鄉", "大內區"), ("臺南市", "西港鄉", "西港區"), ("臺南市", "七股鄉", "七股區"),
    ("臺南市", "將軍鄉", "將軍區"), ("臺南市", "北門鄉", "北門區"), ("臺南市", "新市鄉", "新市區"),
    ("臺南市", "安定鄉", "安定區"), ("臺南市", "山上鄉", "山上區"), ("臺南市", "玉井鄉", "玉井區"),
    ("臺南市", "楠西鄉", "楠西區"), ("臺南市", "南化鄉", "南化區"), ("臺南市", "左鎮鄉", "左鎮區"),
    ("臺南市", "仁德鄉", "仁德區"), ("臺南市", "歸仁鄉", "歸仁區"), ("臺南市", "關廟鄉", "關廟區"),
    ("臺南市", "龍崎鄉", "龍崎區"),
    ("高雄市", "鳳山市", "鳳山區"), ("高雄市", "岡山鎮", "岡山區"), ("高雄市", "旗山鎮", "旗山區"),
    ("高雄市", "美濃鎮", "美濃區"), ("高雄市", "林園鄉", "林園區"), ("高雄市", "大寮鄉", "大寮區"),
    ("高雄市", "大樹鄉", "大樹區"), ("高雄市", "大社鄉", "大社區"), ("高雄市", "仁武鄉", "仁武區"),
    ("高雄市", "鳥松鄉", "鳥松區"), ("高雄市", "橋頭鄉", "橋頭區"), ("高雄市", "燕巢鄉", "燕巢區"),
    ("高雄市", "田寮鄉", "田寮區"), ("高雄市", "阿蓮鄉", "阿蓮區"), ("高雄市", "路竹鄉", "路竹區"),
    ("高雄市", "湖內鄉", "湖內區"), ("高雄市", "茄萣鄉", "茄萣區"), ("高雄市", "永安鄉", "永安區"),
    ("高雄市", "彌陀鄉", "彌陀區"), ("高雄市", "梓官鄉", "梓官區"), ("高雄市", "六龜鄉", "六龜區"),
    ("高雄市", "甲仙鄉", "甲仙區"), ("高雄市", "杉林鄉", "杉林區"), ("高雄市", "內門鄉", "內門區"),
    ("高雄市", "茂林鄉", "茂林區"), ("高雄市", "桃源鄉", "桃源區"), ("高雄市", "那瑪夏鄉", "那瑪夏區"),
]


def is_merged_city(c: str) -> bool:
    return c in ("新北市", "桃園市", "臺中市", "臺南市", "高雄市")


def match_city_prefix(cs):
    best = None
    for a, canon in CITY_ALIASES:
        ac = list(a)
        if len(cs) >= len(ac) and cs[: len(ac)] == ac:
            if best is None or len(ac) > best[0]:
                best = (len(ac), canon)
    return best


def normalize_district_prefix(city: str, rest: str) -> str:
    if not is_merged_city(city):
        return rest
    for c, old, new in OLD_COUNTY_CITY:
        if c == city and rest.startswith(old):
            return new + rest[len(old):]
    return rest


def tw_city_normalize(val: str) -> str:
    h = to_halfwidth(val)
    s = "".join(c for c in h if not c.isspace())
    cs = list(s)
    for a, canon in CITY_ALIASES:
        if s == a:
            return canon
    hit = match_city_prefix(cs)
    if hit is not None:
        length, canon = hit
        rest = "".join(cs[length:])
        rest = normalize_district_prefix(canon, rest)
        return canon + rest
    return s


class Address:
    def __init__(self):
        self.zip = None
        self.city = None
        self.district = None
        self.village = None
        self.neighborhood = None
        self.road = None
        self.section = None
        self.lane = None
        self.alley = None
        self.sub_alley = None
        self.number = None
        self.sub_number = None
        self.floor = None
        self.sub_floor = None
        self.room = None
        self.rest = None

    def to_json(self):
        return {
            "zip": self.zip,
            "city": self.city,
            "district": self.district,
            "village": self.village,
            "neighborhood": self.neighborhood,
            "road": self.road,
            "section": self.section,
            "lane": self.lane,
            "alley": self.alley,
            "sub_alley": self.sub_alley,
            "number": self.number,
            "sub_number": self.sub_number,
            "floor": self.floor,
            "sub_floor": self.sub_floor,
            "room": self.room,
            "rest": self.rest,
        }

    @staticmethod
    def floor_text(f: int) -> str:
        if f < 0:
            return f"地下{-f}樓"
        return f"{f}樓"

    def normalized(self) -> str:
        s = []
        if self.city is not None:
            s.append(self.city)
        if self.district is not None:
            s.append(self.district)
        if self.road is not None:
            s.append(self.road)
        if self.section is not None:
            try:
                s.append(tw_int_to_cn(self.section))
            except ParamError:
                s.append(str(self.section))
            s.append("段")
        if self.lane is not None:
            s.append(self.lane)
            s.append("巷")
        if self.alley is not None:
            s.append(self.alley)
            s.append("弄")
        if self.sub_alley is not None:
            s.append(self.sub_alley)
            s.append("衖")
        if self.number is not None:
            s.append(self.number)
            s.append("號")
            if self.sub_number is not None:
                s.append("之")
                s.append(self.sub_number)
                if self.floor is not None or self.room is not None:
                    s.append(",")
        if self.floor is not None:
            s.append(self.floor_text(self.floor))
            if self.sub_floor is not None:
                s.append("之")
                s.append(str(self.sub_floor))
        if self.room is not None:
            if self.sub_floor is not None:
                s.append(",")
            s.append(self.room)
            s.append("室")
        if self.rest is not None:
            s.append(self.rest)
        return "".join(s)

    def key(self) -> str:
        def o(v):
            return "" if v is None else v

        def n(v):
            return "" if v is None else str(v)

        return "|".join([
            o(self.city),
            o(self.district),
            o(self.road),
            n(self.section),
            o(self.lane),
            o(self.alley),
            o(self.sub_alley),
            o(self.number),
            o(self.sub_number),
            n(self.floor),
            n(self.sub_floor),
            o(self.room),
        ])


def is_num_char(c: str) -> bool:
    return ("0" <= c <= "9") or is_numeral_char(c)


def read_num(cs, i):
    s = i
    while i < len(cs) and is_num_char(cs[i]):
        i += 1
    return "".join(cs[s:i]), i


def num_of(t: str):
    try:
        return parse_nonneg(t)
    except ParamError:
        return None


def norm_num_token(t: str) -> str:
    v = num_of(t)
    return str(v) if v is not None else t


SEP = ("之", "-", "~", "～")


def read_num_pair(cs, i):
    a, j = read_num(cs, i)
    if a == "":
        return None
    sub = None
    if j < len(cs) and cs[j] in SEP:
        b, k = read_num(cs, j + 1)
        if b != "":
            sub = b
            j = k
    return a, sub, j


def find_from(cs, start, pred):
    for k in range(start, len(cs)):
        if pred(cs[k]):
            return k
    return None


def read_sub_floor(cs, i, a: Address) -> int:
    if a.sub_floor is None and i < len(cs) and cs[i] in SEP:
        b, k = read_num(cs, i + 1)
        if b != "":
            a.sub_floor = num_of(b)
            return k
    return i


def find_tail_start(cs, frm):
    k = frm
    while k < len(cs):
        c = cs[k]
        if c == "地" and k + 1 < len(cs) and cs[k + 1] == "下":
            t, _ = read_num(cs, k + 2)
            if t != "":
                return k
        if (c == "B" or c == "b") and k > frm:
            t, j = read_num(cs, k + 1)
            if t != "" and all("0" <= x <= "9" for x in t) and (j >= len(cs) or cs[j] in ("F", "f", "樓", "-", "之")):
                return k
        if is_num_char(c) and not (k > frm and is_num_char(cs[k - 1])):
            pair = read_num_pair(cs, k)
            if pair is not None:
                _, _, j = pair
                if j < len(cs) and cs[j] in ("巷", "弄", "衖", "號", "樓", "楼", "F", "f"):
                    return k
                if j >= len(cs) and k > frm:
                    prev = cs[k - 1]
                    if prev in ("路", "街", "道", "段", "里", "村"):
                        return k
        k += 1
    return None


def parse_address(addr: str) -> Address:
    a = Address()
    h = to_halfwidth(addr)
    h = "".join("-" if c in "—–−─" else c for c in h)
    h = h.strip("|")
    cs = ["|" if (c == "," or c == "，" or c.isspace()) else c for c in h]
    for pre in ("臺灣", "台灣"):
        p = list(pre)
        if len(cs) >= 2 and cs[:2] == p:
            del cs[:2]
    i = 0
    d, j = read_num(cs, 0)
    if d != "" and all("0" <= c <= "9" for c in d):
        end = j
        zipv = d
        if j < len(cs) and cs[j] == "-":
            d2, k = read_num(cs, j + 1)
            if len(d) == 3 and len(d2) in (2, 3) and d2 != "" and all("0" <= c <= "9" for c in d2):
                zipv = d + d2
                end = k
        next_is_digit = end < len(cs) and ("0" <= cs[end] <= "9")
        if (not next_is_digit) and len(zipv) in (3, 5, 6) and end < len(cs):
            a.zip = zipv
            i = end
        elif (not next_is_digit) and len(d) == 3 and end < len(cs) and not ("0" <= cs[end] <= "9") and j < len(cs) and cs[j] != "號":
            if cs[end] not in ("巷", "弄", "樓", "段", "號", "F", "f", "之"):
                a.zip = d
                i = end

    hit = match_city_prefix(cs[i:])
    if hit is not None:
        length, canon = hit
        a.city = canon
        i += length

    tail_start = find_tail_start(cs, i)
    head_end = len(cs) if tail_start is None else tail_start
    head = cs[i:head_end]
    hpos = 0

    k_qu = find_from(head, 0, lambda c: c == "區")
    k_other = find_from(head, 0, lambda c: c in ("鄉", "鎮", "市", "巿"))
    if k_qu is not None and k_other is not None:
        if k_qu > k_other and k_qu - k_other <= 3:
            k_d = k_qu
        elif k_qu < k_other:
            k_d = k_qu
        else:
            k_d = k_other
    elif k_qu is not None:
        k_d = k_qu
    else:
        k_d = k_other
    if k_d is not None and k_d >= 1:
        dname = "".join(head[: k_d + 1]).replace("巿", "市")
        if a.city is not None:
            dname = normalize_district_prefix(a.city, dname)
        a.district = dname
        hpos = k_d + 1

    k = find_from(head, hpos, lambda c: c in ("村", "里"))
    if k is not None:
        road_before = False
        r = find_from(head, hpos, lambda c: c in ("路", "街", "道"))
        if r is not None and r < k:
            road_before = True
        if k > hpos and not road_before:
            a.village = "".join(head[hpos : k + 1])
            hpos = k + 1

    k = find_from(head, hpos, lambda c: c == "鄰")
    if k is not None:
        t = "".join(head[hpos:k])
        if t != "" and all(is_num_char(c) for c in t):
            a.neighborhood = num_of(t)
            hpos = k + 1

    if hpos < len(head):
        rem = head[hpos:]
        road_part = list(rem)
        if rem and rem[-1] == "段":
            kk = len(rem) - 1
            while kk > 0 and is_num_char(rem[kk - 1]):
                kk -= 1
            if kk < len(rem) - 1:
                t = "".join(rem[kk : len(rem) - 1])
                a.section = num_of(t)
                road_part = rem[:kk]
        if road_part:
            a.road = "".join(road_part)

    rest_chars = []
    if tail_start is not None:
        i = tail_start
    else:
        i = len(cs)
    while i < len(cs):
        c = cs[i]
        if c == "地" and i + 1 < len(cs) and cs[i + 1] == "下":
            t, j = read_num(cs, i + 2)
            if t != "":
                j2 = j
                if j2 < len(cs) and cs[j2] in ("樓", "楼"):
                    j2 += 1
                v = num_of(t)
                a.floor = None if v is None else -v
                i = j2
                i = read_sub_floor(cs, i, a)
                continue
        if (c == "B" or c == "b") and a.number is not None:
            t, j = read_num(cs, i + 1)
            if t != "" and all("0" <= x <= "9" for x in t):
                j2 = j
                if j2 < len(cs) and cs[j2] in ("F", "f", "樓"):
                    j2 += 1
                v = num_of(t)
                a.floor = None if v is None else -v
                i = j2
                i = read_sub_floor(cs, i, a)
                continue
        if is_num_char(c):
            pair = read_num_pair(cs, i)
            if pair is not None:
                m, sub, j = pair
                if j < len(cs):
                    u = cs[j]
                    if u == "巷" and a.lane is None and a.number is None:
                        a.lane = norm_num_token(m)
                        i = j + 1
                        continue
                    if u == "弄" and a.alley is None and a.number is None:
                        a.alley = norm_num_token(m)
                        i = j + 1
                        continue
                    if u == "衖" and a.sub_alley is None and a.number is None:
                        a.sub_alley = norm_num_token(m)
                        i = j + 1
                        continue
                    if u == "號" and a.number is None:
                        a.number = norm_num_token(m)
                        a.sub_number = None if sub is None else norm_num_token(sub)
                        i = j + 1
                        if a.sub_number is None and i < len(cs) and cs[i] in ("之", "-"):
                            b, k2 = read_num(cs, i + 1)
                            if b != "" and not (k2 < len(cs) and cs[k2] in ("樓", "楼", "F", "f")):
                                a.sub_number = norm_num_token(b)
                                i = k2
                        continue
                    if u in ("樓", "楼") and a.floor is None:
                        a.floor = num_of(m)
                        a.sub_floor = None if sub is None else num_of(sub)
                        i = j + 1
                        if a.sub_floor is None:
                            i = read_sub_floor(cs, i, a)
                        continue
                    if u in ("F", "f") and a.floor is None:
                        a.floor = num_of(m)
                        a.sub_floor = None if sub is None else num_of(sub)
                        i = j + 1
                        if a.sub_floor is None:
                            i = read_sub_floor(cs, i, a)
                        continue
                    if u in ("室", "戶") and a.room is None:
                        a.room = norm_num_token(m)
                        i = j + 1
                        continue
                    if u == "段" and a.section is None and a.road is None:
                        a.section = num_of(m)
                        i = j + 1
                        continue
        if c != "|":
            rest_chars.append(c)
        i += 1
    if rest_chars:
        a.rest = "".join(rest_chars)
    return a
