"""台灣長鬃山羊 Python 版：門牌、TWD97 與輕量空間運算。不依賴 PostgreSQL。"""

__version__ = "0.1.0"

from .address import (
    ParamError,
    parse_address,
    tw_city_normalize as shanyang_tw_city_normalize,
    tw_cn_to_int as shanyang_tw_cn_to_int,
    tw_int_to_cn as shanyang_tw_int_to_cn,
)
from .geo import (
    bbox_deg as shanyang_bbox_deg,
    bearing_deg as shanyang_bearing_deg,
    dms_to_dd as shanyang_dms_to_dd,
    geohash_decode as shanyang_geohash_decode,
    geohash_encode as shanyang_geohash_encode,
    haversine_m as shanyang_haversine_m,
    point_in_polygon as shanyang_point_in_polygon,
    tw_in_bounds as shanyang_tw_in_bounds,
    twd97_to_wgs84 as shanyang_twd97_to_wgs84,
    wgs84_to_twd97 as shanyang_wgs84_to_twd97,
)


def _none_if_any_none(fn):
    def wrapped(*args, **kwargs):
        if any(a is None for a in args) or any(v is None for v in kwargs.values()):
            return None
        return fn(*args, **kwargs)
    wrapped.__name__ = fn.__name__
    wrapped.__doc__ = fn.__doc__
    return wrapped


shanyang_tw_cn_to_int = _none_if_any_none(shanyang_tw_cn_to_int)
shanyang_tw_int_to_cn = _none_if_any_none(shanyang_tw_int_to_cn)
shanyang_tw_city_normalize = _none_if_any_none(shanyang_tw_city_normalize)
shanyang_twd97_to_wgs84 = _none_if_any_none(shanyang_twd97_to_wgs84)
shanyang_wgs84_to_twd97 = _none_if_any_none(shanyang_wgs84_to_twd97)
shanyang_tw_in_bounds = _none_if_any_none(shanyang_tw_in_bounds)
shanyang_dms_to_dd = _none_if_any_none(shanyang_dms_to_dd)
shanyang_haversine_m = _none_if_any_none(shanyang_haversine_m)
shanyang_bearing_deg = _none_if_any_none(shanyang_bearing_deg)
shanyang_bbox_deg = _none_if_any_none(shanyang_bbox_deg)
shanyang_point_in_polygon = _none_if_any_none(shanyang_point_in_polygon)
shanyang_geohash_encode = _none_if_any_none(shanyang_geohash_encode)
shanyang_geohash_decode = _none_if_any_none(shanyang_geohash_decode)


def shanyang_parse_tw_address(addr: str):
    if addr is None:
        return None
    return parse_address(addr).to_json()


def shanyang_normalize_tw_address(addr: str):
    if addr is None:
        return None
    return parse_address(addr).normalized()


def shanyang_tw_address_key(addr: str):
    if addr is None:
        return None
    return parse_address(addr).key()


__all__ = [
    "ParamError",
    "shanyang_tw_cn_to_int",
    "shanyang_tw_int_to_cn",
    "shanyang_tw_city_normalize",
    "shanyang_parse_tw_address",
    "shanyang_normalize_tw_address",
    "shanyang_tw_address_key",
    "shanyang_twd97_to_wgs84",
    "shanyang_wgs84_to_twd97",
    "shanyang_tw_in_bounds",
    "shanyang_dms_to_dd",
    "shanyang_haversine_m",
    "shanyang_bearing_deg",
    "shanyang_bbox_deg",
    "shanyang_point_in_polygon",
    "shanyang_geohash_encode",
    "shanyang_geohash_decode",
]
