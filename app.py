from datetime import datetime
from hashlib import sha256

import streamlit as st
from PIL import Image

from vision_poc.image_io import MAX_IMAGE_BYTES, ImageValidationError, load_image
from vision_poc.inspection.rule_based import (
    RuleBasedConfig,
    RuleBasedInspectionEngine,
)
from vision_poc.models import InspectionResult
from vision_poc.roi import ROI, ROIValidationError, crop_image, draw_roi_overlay


def _render_latest_result(record: dict[str, object]) -> None:
    result = record["result"]
    if not isinstance(result, InspectionResult):
        return

    st.subheader("검사 결과")
    decision = result.decision.value
    if decision == "OK":
        st.success(f"판정: {decision}")
    else:
        st.error(f"판정: {decision}")

    metric_columns = st.columns(3)
    metric_columns[0].metric("PoC 점수", f"{result.score:.1f} / 100")
    metric_columns[1].metric(
        "결함 후보 비율",
        f"{result.metrics['defect_candidate_ratio']:.1%}",
    )
    metric_columns[2].metric(
        "ROI 평균 밝기",
        f"{result.metrics['mean_grayscale']:.1f} / 255",
    )
    st.caption("점수는 규칙에서 계산한 참고값이며 모델 신뢰도나 생산 품질 보증이 아닙니다.")
    st.write(f"**사용 방법:** {result.method}")
    st.write(result.explanation)


def _render_history() -> None:
    st.subheader("현재 세션의 검사 결과")
    history = st.session_state.get("inspection_history", [])
    if history:
        st.dataframe(history, hide_index=True, width="stretch")
        st.caption("결과는 현재 앱 세션에만 유지되며 앱을 다시 시작하면 초기화됩니다.")
    else:
        st.info("검사를 실행하면 결과가 이 표에 추가됩니다.")


def _render_roi_settings() -> tuple[ROI | None, int, int, float]:
    st.sidebar.subheader("검사 설정")
    st.sidebar.caption("ROI는 이미지 크기에 대한 백분율입니다.")

    state_defaults = {
        "roi_x_pct": 0.0,
        "roi_y_pct": 0.0,
        "roi_width_pct": 100.0,
        "roi_height_pct": 100.0,
        "intensity_min": 30,
        "intensity_max": 220,
        "max_defect_pct": 5.0,
    }
    for key, default in state_defaults.items():
        st.session_state.setdefault(key, default)

    roi_x = st.sidebar.slider(
        "ROI 왼쪽 위치 (%)",
        min_value=0.0,
        max_value=99.0,
        step=0.5,
        key="roi_x_pct",
    )
    max_width = round(100.0 - roi_x, 1)
    if st.session_state["roi_width_pct"] > max_width:
        st.session_state["roi_width_pct"] = max_width
    roi_width = st.sidebar.slider(
        "ROI 너비 (%)",
        min_value=0.5,
        max_value=max_width,
        step=0.5,
        key="roi_width_pct",
    )

    roi_y = st.sidebar.slider(
        "ROI 위쪽 위치 (%)",
        min_value=0.0,
        max_value=99.0,
        step=0.5,
        key="roi_y_pct",
    )
    max_height = round(100.0 - roi_y, 1)
    if st.session_state["roi_height_pct"] > max_height:
        st.session_state["roi_height_pct"] = max_height
    roi_height = st.sidebar.slider(
        "ROI 높이 (%)",
        min_value=0.5,
        max_value=max_height,
        step=0.5,
        key="roi_height_pct",
    )

    st.sidebar.caption("밝기 허용 범위: 0~255")
    intensity_min = int(
        st.sidebar.number_input(
            "밝기 하한",
            min_value=0,
            max_value=255,
            step=1,
            key="intensity_min",
        )
    )
    intensity_max = int(
        st.sidebar.number_input(
            "밝기 상한",
            min_value=0,
            max_value=255,
            step=1,
            key="intensity_max",
        )
    )
    max_defect_pct = float(
        st.sidebar.slider(
            "허용 결함 후보 비율 (%)",
            min_value=0.0,
            max_value=100.0,
            step=0.1,
            key="max_defect_pct",
        )
    )

    try:
        roi = ROI(
            x=roi_x / 100,
            y=roi_y / 100,
            width=roi_width / 100,
            height=roi_height / 100,
        )
    except ROIValidationError as exc:
        st.sidebar.error(f"ROI 설정을 확인해 주세요: {exc}")
        roi = None

    return roi, intensity_min, intensity_max, max_defect_pct


def _make_history_row(
    filename: str,
    image: Image.Image,
    roi: ROI,
    result: InspectionResult,
    timestamp: str,
) -> dict[str, str]:
    return {
        "파일명": filename,
        "검사 시각": timestamp,
        "이미지 크기": f"{image.width} × {image.height}",
        "ROI (x, y, 너비, 높이)": (
            f"{roi.x:.1%}, {roi.y:.1%}, {roi.width:.1%}, {roi.height:.1%}"
        ),
        "결함 후보 비율": f"{result.metrics['defect_candidate_ratio']:.2%}",
        "점수": f"{result.score:.1f} / 100",
        "판정": result.decision.value,
    }


def main() -> None:
    st.set_page_config(page_title="비전검사 PoC", layout="wide")
    st.title("비전검사 PoC 웹앱")
    st.caption(
        "규칙 기반 분석 데모입니다. 생산 승인, 안전 판단 또는 품질 보증 용도로 사용하지 마세요."
    )
    st.warning(
        "기본 밝기 범위와 임계값은 실제 현장 샘플로 검증되지 않았습니다. "
        "PoC 점수는 모델 신뢰도나 불량 확률이 아닙니다."
    )

    uploaded_file = st.file_uploader(
        "검사 이미지 업로드 (PNG, JPG, JPEG / 최대 10 MB)",
        type=["png", "jpg", "jpeg"],
        max_upload_size=10,
    )
    st.session_state.setdefault("inspection_history", [])

    if uploaded_file is None:
        st.info("이미지 한 장을 선택하면 원본과 ROI를 확인할 수 있습니다.")
    else:
        image_bytes = uploaded_file.getvalue()
        try:
            image = load_image(
                image_bytes,
                uploaded_file.name,
                max_bytes=MAX_IMAGE_BYTES,
            )
        except ImageValidationError as exc:
            st.error(f"이미지를 처리할 수 없습니다. {exc}")
        else:
            roi, intensity_min, intensity_max, max_defect_pct = (
                _render_roi_settings()
            )
            st.caption(
                f"이미지 크기: {image.width} × {image.height} px · "
                f"파일 크기: {len(image_bytes) / (1024 * 1024):.2f} MB"
            )

            if roi is not None:
                roi_bounds = roi.to_pixel_bounds(*image.size)
                preview_columns = st.columns(3)
                with preview_columns[0]:
                    st.image(image, caption="원본 이미지", width="stretch")
                with preview_columns[1]:
                    st.image(
                        draw_roi_overlay(image, roi),
                        caption="ROI 위치",
                        width="stretch",
                    )
                with preview_columns[2]:
                    st.image(
                        crop_image(image, roi),
                        caption="실제 분석 대상 ROI",
                        width="stretch",
                    )
                st.caption(
                    f"ROI 픽셀 범위: x={roi_bounds[0]}~{roi_bounds[2]}, "
                    f"y={roi_bounds[1]}~{roi_bounds[3]} (오른쪽/아래 경계 제외)"
                )

            config_is_valid = intensity_min < intensity_max
            if not config_is_valid:
                st.sidebar.error("밝기 하한은 밝기 상한보다 작아야 합니다.")

            can_inspect = roi is not None and config_is_valid
            run_inspection = st.button(
                "검사 실행",
                type="primary",
                disabled=not can_inspect,
            )

            if run_inspection and roi is not None:
                config = RuleBasedConfig(
                    intensity_min=intensity_min,
                    intensity_max=intensity_max,
                    max_defect_ratio=max_defect_pct / 100,
                )
                result = RuleBasedInspectionEngine(config).inspect(image, roi)
                timestamp = datetime.now().astimezone().isoformat(
                    timespec="seconds"
                )
                signature = (
                    sha256(image_bytes).hexdigest(),
                    roi,
                    config,
                )
                row = _make_history_row(
                    uploaded_file.name,
                    image,
                    roi,
                    result,
                    timestamp,
                )
                st.session_state["inspection_history"].append(row)
                st.session_state["latest_inspection"] = {
                    "signature": signature,
                    "result": result,
                }

            if roi is not None and config_is_valid:
                current_signature = (
                    sha256(image_bytes).hexdigest(),
                    roi,
                    RuleBasedConfig(
                        intensity_min=intensity_min,
                        intensity_max=intensity_max,
                        max_defect_ratio=max_defect_pct / 100,
                    ),
                )
                latest = st.session_state.get("latest_inspection")
                if latest and latest["signature"] == current_signature:
                    _render_latest_result(latest)
                else:
                    st.info("현재 이미지와 설정으로 검사를 실행해 결과를 확인하세요.")

    st.divider()
    _render_history()


if __name__ == "__main__":
    main()
