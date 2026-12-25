"""Layer 2 & 3: TWD97 TM2 <-> WGS84, bounds, DMS, haversine, bearing, bbox, point-in-polygon, geohash."""

import math
from .address import ParamError, to_halfwidth

A = 6378137.0
B = 6356752.314245
K0 = 0.9999
DX = 250000.0
DY = 0.0
EARTH_R = 6371008.8


def check_zone(zone: int) -> float:
    if zone in (121, 119):
        return math.radians(float(zone))
    raise ParamError(
        f"zone must be 121 (Taiwan main island) or 119 (Penghu/Kinmen/Matsu), got {zone}"
    )


def check_latlon(lat: float, lon: float) -> None:
    if not math.isfinite(lat) or not math.isfinite(lon):
        raise ParamError("latitude/longitude must be finite numbers")
    if not (-90.0 <= lat <= 90.0):
        raise ParamError(f"latitude out of range [-90, 90]: {lat}")
    if not (-180.0 <= lon <= 180.0):
        raise ParamError(f"longitude out of range [-180, 180]: {lon}")


def round_to(v: float, digits: int) -> float:
    f = 10.0 ** digits
    # Rust f64::round is half away from zero; Python round is half to even.
    scaled = v * f
    if scaled >= 0:
        r = math.floor(scaled + 0.5)
    else:
        r = math.ceil(scaled - 0.5)
    r = r / f
    if r == 0.0:
        return 0.0
    return r


def meridian_arc(phi: float, e2: float) -> float:
    return A * (
        (1.0 - e2 / 4.0 - 3.0 * e2 * e2 / 64.0 - 5.0 * e2 * e2 * e2 / 256.0) * phi
        - (3.0 * e2 / 8.0 + 3.0 * e2 * e2 / 32.0 + 45.0 * e2 * e2 * e2 / 1024.0) * math.sin(2.0 * phi)
        + (15.0 * e2 * e2 / 256.0 + 45.0 * e2 * e2 * e2 / 1024.0) * math.sin(4.0 * phi)
        - (35.0 * e2 * e2 * e2 / 3072.0) * math.sin(6.0 * phi)
    )


def wgs84_to_twd97_xy(lat: float, lon: float, zone: int):
    lon0 = check_zone(zone)
    check_latlon(lat, lon)
    e2 = (A * A - B * B) / (A * A)
    ep2 = (A * A - B * B) / (B * B)
    phi = math.radians(lat)
    lam = math.radians(lon)
    n = A / math.sqrt(1.0 - e2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = ep2 * math.cos(phi) ** 2
    aa = (lam - lon0) * math.cos(phi)
    m = meridian_arc(phi, e2)
    x = DX + K0 * n * (
        aa
        + (1.0 - t + c) * aa ** 3 / 6.0
        + (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * ep2) * aa ** 5 / 120.0
    )
    y = DY + K0 * (
        m
        + n * math.tan(phi) * (
            aa * aa / 2.0
            + (5.0 - t + 9.0 * c + 4.0 * c * c) * aa ** 4 / 24.0
            + (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * ep2) * aa ** 6 / 720.0
        )
    )
    return x, y


def twd97_to_wgs84_ll(x: float, y: float, zone: int):
    lon0 = check_zone(zone)
    if not math.isfinite(x) or not math.isfinite(y):
        raise ParamError("x/y must be finite numbers")
    e2 = (A * A - B * B) / (A * A)
    ep2 = (A * A - B * B) / (B * B)
    e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))
    m = (y - DY) / K0
    mu = m / (A * (1.0 - e2 / 4.0 - 3.0 * e2 * e2 / 64.0 - 5.0 * e2 * e2 * e2 / 256.0))
    p1 = (
        mu
        + (3.0 * e1 / 2.0 - 27.0 * e1 ** 3 / 32.0) * math.sin(2.0 * mu)
        + (21.0 * e1 * e1 / 16.0 - 55.0 * e1 ** 4 / 32.0) * math.sin(4.0 * mu)
        + (151.0 * e1 ** 3 / 96.0) * math.sin(6.0 * mu)
        + (1097.0 * e1 ** 4 / 512.0) * math.sin(8.0 * mu)
    )
    c1 = ep2 * math.cos(p1) ** 2
    t1 = math.tan(p1) ** 2
    s2 = math.sin(p1) ** 2
    n1 = A / math.sqrt(1.0 - e2 * s2)
    r1 = A * (1.0 - e2) / (1.0 - e2 * s2) ** 1.5
    d = (x - DX) / (n1 * K0)
    phi = p1 - (n1 * math.tan(p1) / r1) * (
        d * d / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1 * c1 - 9.0 * ep2) * d ** 4 / 24.0
        + (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1 * t1 - 252.0 * ep2 - 3.0 * c1 * c1) * d ** 6 / 720.0
    )
    lam = lon0 + (
        d
        - (1.0 + 2.0 * t1 + c1) * d ** 3 / 6.0
        + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1 * c1 + 8.0 * ep2 + 24.0 * t1 * t1) * d ** 5 / 120.0
    ) / math.cos(p1)
    lat = math.degrees(phi)
    lon = math.degrees(lam)
    for _ in range(3):
        fx, fy = wgs84_to_twd97_xy(lat, lon, zone)
        ex = x - fx
        ey = y - fy
        if abs(ex) < 1e-9 and abs(ey) < 1e-9:
            break
        h = 1e-6
        x_lat, y_lat = wgs84_to_twd97_xy(lat + h, lon, zone)
        x_lon, y_lon = wgs84_to_twd97_xy(lat, lon + h, zone)
        a11 = (x_lat - fx) / h
        a21 = (y_lat - fy) / h
        a12 = (x_lon - fx) / h
        a22 = (y_lon - fy) / h
        det = a11 * a22 - a12 * a21
        if det == 0.0:
            break
        lat += (ex * a22 - a12 * ey) / det
        lon += (a11 * ey - ex * a21) / det
    return lat, lon


def twd97_to_wgs84(x: float, y: float, zone: int = 121):
    lat, lon = twd97_to_wgs84_ll(x, y, zone)
    return {"lat": round_to(lat, 9), "lon": round_to(lon, 9)}


def wgs84_to_twd97(lat: float, lon: float, zone: int = 121):
    x, y = wgs84_to_twd97_xy(lat, lon, zone)
    return {"x": round_to(x, 4), "y": round_to(y, 4)}


def tw_in_bounds(lat: float, lon: float) -> bool:
    if not math.isfinite(lat) or not math.isfinite(lon):
        return False
    boxes = [
        (21.80, 25.40, 119.90, 122.10),
        (23.10, 23.85, 119.30, 119.75),
        (24.35, 24.55, 118.20, 118.55),
        (25.90, 26.40, 119.85, 120.55),
        (20.60, 20.80, 116.65, 116.80),
        (10.30, 10.45, 114.30, 114.45),
    ]
    return any(a <= lat <= b and c <= lon <= d for a, b, c, d in boxes)


def dms_to_dd(dms: str) -> float:
    h = to_halfwidth(dms)
    cs = list(h.strip())
    n = len(cs)

    def skip_ws(i):
        while i < len(cs) and cs[i].isspace():
            i += 1
        return i

    def read_number(i):
        s = i
        dot = False
        while i < len(cs) and (("0" <= cs[i] <= "9") or (cs[i] == "." and not dot)):
            if cs[i] == ".":
                dot = True
            i += 1
        if i == s:
            return None
        t = "".join(cs[s:i])
        try:
            return float(t), i
        except ValueError:
            return None

    sign = 1.0
    i = skip_ws(0)
    if i < n and cs[i] in ("-", "+"):
        if cs[i] == "-":
            sign = -1.0
        i += 1
    i = skip_ws(i)
    hemi = None
    if i < n and cs[i].upper() in ("N", "S", "E", "W"):
        hemi = cs[i].upper()
        i += 1
    i = skip_ws(i)
    got = read_number(i)
    if got is None:
        raise ParamError(f'invalid DMS: no degrees in "{dms}"')
    deg, j = got
    deg_is_int = "." not in cs[:j]
    i = j
    i = skip_ws(i)
    if i < n and cs[i] in ("°", "d", "D", "度"):
        i += 1
    minutes = 0.0
    seconds = 0.0
    have_min = False
    i = skip_ws(i)
    if i < n and "0" <= cs[i] <= "9":
        if not deg_is_int:
            raise ParamError(f'invalid DMS: fractional degrees followed by more numbers in "{dms}"')
        m, j = read_number(i)
        minutes = m
        have_min = True
        i = j
        i = skip_ws(i)
        if i < n and cs[i] in ("'", "′", "m", "M", "分"):
            i += 1
        i = skip_ws(i)
        if i < n and "0" <= cs[i] <= "9":
            s, j = read_number(i)
            seconds = s
            i = j
            i = skip_ws(i)
            if i < n and cs[i] in ('"', "″", "”", "s", "S", "秒"):
                if cs[i] != "S" or (i + 1 < n and not cs[i + 1].isspace() and False):
                    i += 1
    i = skip_ws(i)
    if i < n and cs[i].upper() in ("N", "S", "E", "W"):
        if hemi is not None:
            raise ParamError(f'invalid DMS: duplicate hemisphere in "{dms}"')
        hemi = cs[i].upper()
        i += 1
    i = skip_ws(i)
    if i != n:
        rest = "".join(cs[i:])
        raise ParamError(f'invalid DMS: unexpected "{rest}" in "{dms}"')
    if have_min and minutes >= 60.0:
        raise ParamError(f'invalid DMS: minutes must be < 60 in "{dms}"')
    if seconds >= 60.0:
        raise ParamError(f'invalid DMS: seconds must be < 60 in "{dms}"')
    if deg < 0.0:
        raise ParamError("invalid DMS")
    v = deg + minutes / 60.0 + seconds / 3600.0
    if hemi is not None:
        if hemi in ("S", "W"):
            if sign < 0.0:
                raise ParamError(f'invalid DMS: both \'-\' and {hemi} in "{dms}"')
            v = -v
        limit = 90.0 if hemi in ("N", "S") else 180.0
        if abs(v) > limit:
            raise ParamError(f'DMS value out of range for {hemi}: "{dms}"')
    v *= sign
    if abs(v) > 180.0:
        raise ParamError(f'DMS value out of range: "{dms}"')
    return round_to(v, 10)


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    check_latlon(lat1, lon1)
    check_latlon(lat2, lon2)
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    h = min(h, 1.0)
    return 2.0 * EARTH_R * math.asin(math.sqrt(h))


def bearing_deg(lat1, lon1, lat2, lon2) -> float:
    check_latlon(lat1, lon1)
    check_latlon(lat2, lon2)
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    b = math.degrees(math.atan2(y, x))
    b = (b + 360.0) % 360.0
    if b >= 360.0:
        b -= 360.0
    return b


def bbox_deg(lat, lon, radius_m):
    check_latlon(lat, lon)
    if not math.isfinite(radius_m) or radius_m < 0.0:
        raise ParamError(f"radius_m must be >= 0, got {radius_m}")
    dlat = math.degrees(radius_m / EARTH_R)
    min_lat = max(lat - dlat, -90.0)
    max_lat = min(lat + dlat, 90.0)
    if min_lat <= -90.0 or max_lat >= 90.0:
        min_lon, max_lon = -180.0, 180.0
    else:
        max_abs = max(abs(lat), abs(min_lat), abs(max_lat))
        coslat = math.cos(math.radians(max_abs))
        dlon = math.degrees(radius_m / (EARTH_R * coslat))
        if dlon >= 180.0:
            min_lon, max_lon = -180.0, 180.0
        else:
            min_lon, max_lon = lon - dlon, lon + dlon
    return {
        "min_lat": round_to(min_lat, 9),
        "max_lat": round_to(max_lat, 9),
        "min_lon": round_to(min_lon, 9),
        "max_lon": round_to(max_lon, 9),
    }


def on_segment(px, py, ax, ay, bx, by) -> bool:
    eps = 1e-12
    cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    length = max(math.sqrt((bx - ax) ** 2 + (by - ay) ** 2), 1e-300)
    if abs(cross / length) > eps:
        return False
    dot = (px - ax) * (bx - ax) + (py - ay) * (by - ay)
    l2 = (bx - ax) ** 2 + (by - ay) ** 2
    return dot >= -eps and dot <= l2 + eps


def _as_number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


def point_in_polygon(lat, lon, polygon) -> bool:
    check_latlon(lat, lon)
    if not isinstance(polygon, list):
        raise ParamError("polygon must be a JSON array of [lat, lon] pairs")
    pts = []
    for k, v in enumerate(polygon):
        if not isinstance(v, list):
            raise ParamError(f"polygon vertex {k} must be a [lat, lon] array")
        if len(v) != 2:
            raise ParamError(f"polygon vertex {k} must have exactly 2 numbers")
        a = _as_number(v[0])
        b = _as_number(v[1])
        if a is None:
            raise ParamError(f"polygon vertex {k} latitude must be a number")
        if b is None:
            raise ParamError(f"polygon vertex {k} longitude must be a number")
        try:
            check_latlon(a, b)
        except ParamError as e:
            raise ParamError(f"polygon vertex {k}: {e}") from e
        pts.append((a, b))
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < 3:
        raise ParamError(f"polygon must have at least 3 distinct vertices, got {len(pts)}")
    px, py = lon, lat
    n = len(pts)
    inside = False
    for k in range(n):
        ay, ax = pts[k]
        by, bx = pts[(k + 1) % n]
        if on_segment(px, py, ax, ay, bx, by):
            return True
        if (ay > py) != (by > py):
            xint = ax + (py - ay) * (bx - ax) / (by - ay)
            if px < xint:
                inside = not inside
    return inside


B32 = b"0123456789bcdefghjkmnpqrstuvwxyz"


def geohash_encode(lat, lon, precision: int = 7) -> str:
    check_latlon(lat, lon)
    if not (1 <= precision <= 12):
        raise ParamError(f"precision must be between 1 and 12, got {precision}")
    lat_min, lat_max = -90.0, 90.0
    lon_min, lon_max = -180.0, 180.0
    out = []
    bit = 0
    ch = 0
    even = True
    while len(out) < precision:
        if even:
            mid = (lon_min + lon_max) / 2.0
            if lon >= mid:
                ch = ch * 2 + 1
                lon_min = mid
            else:
                ch *= 2
                lon_max = mid
        else:
            mid = (lat_min + lat_max) / 2.0
            if lat >= mid:
                ch = ch * 2 + 1
                lat_min = mid
            else:
                ch *= 2
                lat_max = mid
        even = not even
        bit += 1
        if bit == 5:
            out.append(chr(B32[ch]))
            bit = 0
            ch = 0
    return "".join(out)


def geohash_decode(hash_: str):
    h = hash_.strip().lower()
    length = len(h)
    if length == 0 or length > 12:
        raise ParamError(f"geohash length must be between 1 and 12, got {length}")
    lat_min, lat_max = -90.0, 90.0
    lon_min, lon_max = -180.0, 180.0
    even = True
    for c in h:
        if ord(c) > 127:
            raise ParamError(f"invalid geohash character {c!r}")
        b = ord(c)
        try:
            idx = B32.index(b)
        except ValueError:
            raise ParamError(f"invalid geohash character {c!r}") from None
        for bitn in range(4, -1, -1):
            bit = (idx >> bitn) & 1
            if even:
                mid = (lon_min + lon_max) / 2.0
                if bit == 1:
                    lon_min = mid
                else:
                    lon_max = mid
            else:
                mid = (lat_min + lat_max) / 2.0
                if bit == 1:
                    lat_min = mid
                else:
                    lat_max = mid
            even = not even
    return {
        "lat": round_to((lat_min + lat_max) / 2.0, 9),
        "lon": round_to((lon_min + lon_max) / 2.0, 9),
        "min_lat": round_to(lat_min, 9),
        "max_lat": round_to(lat_max, 9),
        "min_lon": round_to(lon_min, 9),
        "max_lon": round_to(lon_max, 9),
    }
