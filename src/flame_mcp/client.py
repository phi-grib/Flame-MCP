"""HTTP client wrapping the full Flame REST API surface.

This client translates every Flame API endpoint into a typed async method.
It is used internally by the MCP resource modules to fulfil tool calls.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import quote, urlencode

import httpx

from flame_mcp.config import get_flame_base_url
from flame_mcp.settings import settings

logger = logging.getLogger("flame_mcp.client")

# Flame object names (models, spaces, predictions, profiles, collections, basket
# items, tokens) are interpolated into REST paths.  Restrict them to a safe
# alphabet so that a crafted value such as ``"x/version/1"`` or ``".."`` cannot
# be decoded by the server into a different endpoint.
_SAFE_SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]{0,127}")


def _seg(value: Any) -> str:
    """Validate and percent-encode a single URL path segment."""
    text = str(value)
    if not _SAFE_SEGMENT.fullmatch(text) or ".." in text:
        raise ValueError(
            f"Invalid identifier {text!r}: use 1-128 characters from "
            "[A-Za-z0-9_.-], starting with a letter or digit"
        )
    return quote(text, safe="")


class FlameAPIError(Exception):
    """Raised when the Flame API returns an unexpected status."""

    def __init__(self, status: int, detail: str, endpoint: str = ""):
        self.status = status
        self.detail = detail
        self.endpoint = endpoint
        super().__init__(f"Flame API [{status}] {endpoint}: {detail}")


class FlameAPIClient:
    """Async HTTP client for the Flame REST API.

    All methods correspond to Flame API endpoints documented in flameAPI.yaml.
    The client expects a running Flame API instance at the configured base URL.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        long_timeout: Optional[float] = None,
    ):
        self.base_url = (base_url or get_flame_base_url()).rstrip("/")
        self.timeout = timeout or settings.flame_api_timeout
        self.long_timeout = long_timeout or settings.flame_api_long_timeout
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                follow_redirects=True,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        long: bool = False,
    ) -> Any:
        client = await self._get_client()
        timeout = httpx.Timeout(self.long_timeout) if long else None
        try:
            # Django's request.POST only parses form data for POST or when
            # Content-Type is application/x-www-form-urlencoded.  httpx's
            # data= kwarg does NOT set the correct content-type for PUT,
            # so we manually encode when doing PUT with form data (no files).
            if method.upper() == "PUT" and data and not files:
                resp = await client.request(
                    method,
                    path,
                    content=urlencode(data).encode(),
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    params=params,
                    timeout=timeout,
                )
            else:
                resp = await client.request(
                    method,
                    path,
                    data=data,
                    files=files,
                    params=params,
                    timeout=timeout,
                )
        except httpx.TimeoutException as exc:
            raise FlameAPIError(408, f"Timeout: {exc}", path) from exc
        except httpx.ConnectError as exc:
            raise FlameAPIError(503, f"Cannot connect to Flame API: {exc}", path) from exc

        if resp.status_code >= 400:
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text
            raise FlameAPIError(resp.status_code, str(detail), path)

        content_type = resp.headers.get("content-type", "")
        if "application/json" in content_type:
            return resp.json()
        if "text/" in content_type or "yaml" in content_type:
            return resp.text
        if resp.status_code == 204:
            return None
        # Try JSON first, fall back to text
        try:
            return resp.json()
        except Exception:
            return resp.text

    # ──────────────────────────────────────────────
    # Health
    # ──────────────────────────────────────────────

    async def alive(self) -> Any:
        """GET /alive — Check if Flame API is alive."""
        return await self._request("GET", "/alive")

    async def ready(self) -> Any:
        """GET /ready — Check if Flame API is ready."""
        return await self._request("GET", "/ready")

    # ──────────────────────────────────────────────
    # Model Management
    # ──────────────────────────────────────────────

    async def list_models(self) -> Any:
        """GET /manage/models — List all models."""
        return await self._request("GET", "/manage/models")

    async def get_model_info(self, modelname: str) -> Any:
        """GET /manage/model/{modelname} — Retrieve model info."""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}")

    async def create_model(self, modelname: str) -> Any:
        """POST /manage/model/{modelname} — Create a new model."""
        return await self._request("POST", f"/manage/model/{_seg(modelname)}")

    async def delete_model(self, modelname: str) -> Any:
        """DELETE /manage/model/{modelname} — Remove model entirely."""
        return await self._request("DELETE", f"/manage/model/{_seg(modelname)}")

    async def publish_model(self, modelname: str) -> Any:
        """PUT /manage/model/{modelname} — Publish dev version."""
        return await self._request("PUT", f"/manage/model/{_seg(modelname)}")

    async def get_model_version_info(self, modelname: str, version: int) -> Any:
        """GET /manage/model/{modelname}/version/{version}"""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}/version/{_seg(version)}")

    async def delete_model_version(self, modelname: str, version: int) -> Any:
        """DELETE /manage/model/{modelname}/version/{version}"""
        return await self._request("DELETE", f"/manage/model/{_seg(modelname)}/version/{_seg(version)}")

    async def get_model_parameters(self, modelname: str, version: int) -> Any:
        """GET /manage/model/{modelname}/version/{version}/parameters"""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/parameters")

    async def get_model_validation(self, modelname: str, version: int) -> Any:
        """GET /manage/model/{modelname}/version/{version}/validation"""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/validation")

    async def get_training_series(self, modelname: str, version: int) -> Any:
        """GET /manage/model/{modelname}/version/{version}/series"""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/series")

    async def get_model_documentation(
        self, modelname: str, version: int, oformat: str = "JSON"
    ) -> Any:
        """GET /manage/model/{modelname}/version/{version}/oformat/{oformat}/documentation"""
        return await self._request(
            "GET",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/oformat/{_seg(oformat)}/documentation",
        )

    async def update_model_documentation(
        self, modelname: str, version: int, documentation: str, oformat: str = "JSON"
    ) -> Any:
        """POST /manage/model/{modelname}/version/{version}/oformat/{oformat}/documentation"""
        return await self._request(
            "POST",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/oformat/{_seg(oformat)}/documentation",
            data={"documentation": documentation},
        )

    async def update_model_labels(
        self, modelname: str, version: int, labels: str
    ) -> Any:
        """POST /manage/model/{modelname}/version/{version}/labels"""
        return await self._request(
            "POST",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/labels",
            data={"labels": labels},
        )

    async def parameters_to_yaml(
        self, modelname: str, version: int, parameters: str = "*"
    ) -> Any:
        """POST /manage/model/{modelname}/version/{version}/parameters2yaml"""
        return await self._request(
            "POST",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/parameters2yaml",
            data={"parameters": parameters},
        )

    async def yaml_to_parameters(
        self, modelname: str, version: int, parameters: str
    ) -> Any:
        """POST /manage/model/{modelname}/version/{version}/yaml2parameters"""
        return await self._request(
            "POST",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/yaml2parameters",
            data={"parameters": parameters},
        )

    async def get_build_status(self, modelname: str, token: str) -> Any:
        """GET /manage/model/{modelname}/token/{token}"""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}/token/{_seg(token)}")

    async def refresh_model(self, modelname: str) -> Any:
        """GET /manage/model/{modelname}/refresh"""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}/refresh", long=True)

    async def check_refresh_status(self, modelname: str) -> Any:
        """GET /manage/model/{modelname}/refresh_test"""
        return await self._request("GET", f"/manage/model/{_seg(modelname)}/refresh_test")

    async def export_model(self, modelname: str, version: int) -> Any:
        """GET /manage/model/{modelname}/version/{version}/export — Start export thread."""
        return await self._request(
            "GET",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/export",
            long=True,
        )

    async def check_export_status(
        self, modelname: str, version: int, temp_dir: str
    ) -> Any:
        """GET /manage/model/{modelname}/version/{version}/temp_dir/{temp_dir}/export_test"""
        return await self._request(
            "GET",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/temp_dir/{_seg(temp_dir)}/export_test",
        )

    async def download_export(
        self, modelname: str, version: int, temp_dir: str
    ) -> Any:
        """GET /manage/model/{modelname}/version/{version}/temp_dir/{temp_dir}/export_download"""
        return await self._request(
            "GET",
            f"/manage/model/{_seg(modelname)}/version/{_seg(version)}/temp_dir/{_seg(temp_dir)}/export_download",
        )

    async def import_model(self, file_content: bytes, filename: str) -> Any:
        """POST /manage/model/import — Upload a .tgz model archive."""
        return await self._request(
            "POST",
            "/manage/model/import",
            files={"model": (filename, file_content, "application/gzip")},
            long=True,
        )

    # ──────────────────────────────────────────────
    # Predictions
    # ──────────────────────────────────────────────

    async def list_predictions(self) -> Any:
        """GET /manage/predictions"""
        return await self._request("GET", "/manage/predictions")

    async def get_prediction_result(self, prediction_name: str) -> Any:
        """GET /manage/prediction/{predictionName}"""
        return await self._request("GET", f"/manage/prediction/{_seg(prediction_name)}")

    async def delete_prediction(self, prediction_name: str) -> Any:
        """DELETE /manage/prediction/{predictionName}"""
        return await self._request("DELETE", f"/manage/prediction/{_seg(prediction_name)}")

    async def predict_sdf(
        self,
        modelname: str,
        version: int,
        sdf_content: str,
        sdf_filename: str = "query.sdf",
        prediction_name: Optional[str] = None,
    ) -> Any:
        """PUT /predict/model/{modelname}/version/{version} — Predict from SDFile."""
        path = f"/predict/model/{_seg(modelname)}/version/{_seg(version)}"
        if prediction_name:
            path += f"/predictionName/{_seg(prediction_name)}"
        return await self._request(
            "PUT",
            path,
            files={"SDF": (sdf_filename, sdf_content.encode(), "chemical/x-mdl-sdfile")},
        )

    async def predict_smiles(
        self,
        modelname: str,
        version: int,
        smiles: str,
        name: Optional[str] = None,
        prediction_name: Optional[str] = None,
    ) -> Any:
        """PUT /predict/model/{modelname}/version/{version}/smiles"""
        path = f"/predict/model/{_seg(modelname)}/version/{_seg(version)}"
        if prediction_name:
            path += f"/predictionName/{_seg(prediction_name)}"
        path += "/smiles"
        data: Dict[str, str] = {"SMILES": smiles}
        if name:
            data["name"] = name
        return await self._request("PUT", path, data=data)

    async def predict_smiles_list(
        self,
        modelname: str,
        version: int,
        smiles_list: List[Dict[str, str]],
        name: Optional[str] = None,
        prediction_name: Optional[str] = None,
    ) -> Any:
        """PUT /predict/model/{modelname}/version/{version}/smiles_list"""
        path = f"/predict/model/{_seg(modelname)}/version/{_seg(version)}"
        if prediction_name:
            path += f"/predictionName/{_seg(prediction_name)}"
        path += "/smiles_list"
        data: Dict[str, str] = {"smiles_list": json.dumps(smiles_list)}
        if name:
            data["name"] = name
        return await self._request("PUT", path, data=data)

    # ──────────────────────────────────────────────
    # Profiling (multi-model prediction)
    # ──────────────────────────────────────────────

    async def list_profiles(self) -> Any:
        """GET /manage/profiles"""
        return await self._request("GET", "/manage/profiles")

    async def get_profile_result(
        self, profile_name: str, item: int = 0
    ) -> Any:
        """GET /manage/profile/{profileName}/{item}"""
        return await self._request("GET", f"/manage/profile/{_seg(profile_name)}/{_seg(item)}")

    async def get_profile_summary(self, profile_name: str) -> Any:
        """GET /manage/profile/{profileName}/summary"""
        return await self._request("GET", f"/manage/profile/{_seg(profile_name)}/summary")

    async def delete_profile(self, profile_name: str) -> Any:
        """DELETE /manage/profile/{profileName}"""
        return await self._request("DELETE", f"/manage/profile/{_seg(profile_name)}")

    async def profile_sdf(
        self,
        endpoints: List[str],
        versions: List[int],
        sdf_content: str,
        sdf_filename: str = "query.sdf",
        profile_name: Optional[str] = None,
    ) -> Any:
        """PUT /predict/profile — Profile with SDFile."""
        path = "/predict/profile"
        if profile_name:
            path += f"/profileName/{_seg(profile_name)}"
        return await self._request(
            "PUT",
            path,
            data={
                "endpoints": json.dumps(endpoints),
                "versions": json.dumps(versions),
            },
            files={"SDF": (sdf_filename, sdf_content.encode(), "chemical/x-mdl-sdfile")},
        )

    async def profile_smiles(
        self,
        endpoints: List[str],
        versions: List[int],
        smiles: str,
        name: Optional[str] = None,
        profile_name: Optional[str] = None,
    ) -> Any:
        """PUT /predict/profile/smiles"""
        path = "/predict/profile"
        if profile_name:
            path += f"/profileName/{_seg(profile_name)}"
        path += "/smiles"
        data: Dict[str, str] = {
            "SMILES": smiles,
            "endpoints": json.dumps(endpoints),
            "versions": json.dumps(versions),
        }
        if name:
            data["name"] = name
        return await self._request("PUT", path, data=data)

    async def profile_smiles_list(
        self,
        endpoints: List[str],
        versions: List[int],
        smiles_list: List[Dict[str, str]],
        name: Optional[str] = None,
        profile_name: Optional[str] = None,
    ) -> Any:
        """PUT /predict/profile/smiles_list"""
        path = "/predict/profile"
        if profile_name:
            path += f"/profileName/{_seg(profile_name)}"
        path += "/smiles_list"
        data: Dict[str, str] = {
            "smiles_list": json.dumps(smiles_list),
            "endpoints": json.dumps(endpoints),
            "versions": json.dumps(versions),
        }
        if name:
            data["name"] = name
        return await self._request("PUT", path, data=data)

    # ──────────────────────────────────────────────
    # Build
    # ──────────────────────────────────────────────

    async def build_model(
        self,
        modelname: str,
        sdf_content: Optional[str] = None,
        sdf_filename: str = "training.sdf",
        parameters: Optional[str] = None,
        incremental: bool = False,
    ) -> Any:
        """POST /build/model/{modelname}"""
        data: Dict[str, str] = {}
        files: Optional[Dict[str, Any]] = None
        if parameters:
            data["parameters"] = parameters
        if incremental:
            data["incremental"] = "true"
        if sdf_content:
            files = {"SDF": (sdf_filename, sdf_content.encode(), "chemical/x-mdl-sdfile")}
        return await self._request(
            "POST",
            f"/build/model/{_seg(modelname)}",
            data=data or None,
            files=files,
            long=True,
        )

    # ──────────────────────────────────────────────
    # Chemical Spaces (smanage)
    # ──────────────────────────────────────────────

    async def list_spaces(self) -> Any:
        """GET /smanage/spaces"""
        return await self._request("GET", "/smanage/spaces")

    async def get_space_info(self, spacename: str) -> Any:
        """GET /smanage/space/{spacename}"""
        return await self._request("GET", f"/smanage/space/{_seg(spacename)}")

    async def create_space(self, spacename: str) -> Any:
        """POST /smanage/space/{spacename}"""
        return await self._request("POST", f"/smanage/space/{_seg(spacename)}")

    async def delete_space(self, spacename: str) -> Any:
        """DELETE /smanage/space/{spacename}"""
        return await self._request("DELETE", f"/smanage/space/{_seg(spacename)}")

    async def publish_space(self, spacename: str) -> Any:
        """PUT /smanage/space/{spacename}"""
        return await self._request("PUT", f"/smanage/space/{_seg(spacename)}")

    async def get_space_version_info(self, spacename: str, version: int) -> Any:
        """GET /smanage/space/{spacename}/version/{version}"""
        return await self._request("GET", f"/smanage/space/{_seg(spacename)}/version/{_seg(version)}")

    async def delete_space_version(self, spacename: str, version: int) -> Any:
        """DELETE /smanage/space/{spacename}/version/{version}"""
        return await self._request("DELETE", f"/smanage/space/{_seg(spacename)}/version/{_seg(version)}")

    async def get_space_parameters(self, spacename: str, version: int) -> Any:
        """GET /smanage/space/{spacename}/version/{version}/parameters"""
        return await self._request(
            "GET", f"/smanage/space/{_seg(spacename)}/version/{_seg(version)}/parameters"
        )

    # ──────────────────────────────────────────────
    # Space Build (sbuild)
    # ──────────────────────────────────────────────

    async def build_space(
        self,
        spacename: str,
        sdf_content: Optional[str] = None,
        sdf_filename: str = "training.sdf",
        parameters: Optional[str] = None,
        incremental: bool = False,
    ) -> Any:
        """POST /sbuild/space/{spacename}"""
        data: Dict[str, str] = {}
        files: Optional[Dict[str, Any]] = None
        if parameters:
            data["parameters"] = parameters
        if incremental:
            data["incremental"] = "true"
        if sdf_content:
            files = {"SDF": (sdf_filename, sdf_content.encode(), "chemical/x-mdl-sdfile")}
        return await self._request(
            "POST",
            f"/sbuild/space/{_seg(spacename)}",
            data=data or None,
            files=files,
            long=True,
        )

    # ──────────────────────────────────────────────
    # Search
    # ──────────────────────────────────────────────

    async def search_sdf(
        self,
        spacename: str,
        version: int,
        sdf_content: str,
        sdf_filename: str = "query.sdf",
        search_name: Optional[str] = None,
        metric: Optional[str] = None,
        numsel: Optional[int] = None,
        cutoff: Optional[float] = None,
    ) -> Any:
        """PUT /search/space/{spacename}/version/{version}"""
        path = f"/search/space/{_seg(spacename)}/version/{_seg(version)}"
        if search_name:
            path += f"/searchName/{_seg(search_name)}"
        params: Dict[str, Any] = {}
        if metric:
            params["metric"] = metric
        if numsel is not None:
            params["numsel"] = numsel
        if cutoff is not None:
            params["cutoff"] = cutoff
        return await self._request(
            "PUT",
            path,
            files={"SDF": (sdf_filename, sdf_content.encode(), "chemical/x-mdl-sdfile")},
            params=params or None,
        )

    async def search_smiles(
        self,
        spacename: str,
        version: int,
        smiles: str,
        name: Optional[str] = None,
        search_name: Optional[str] = None,
        metric: Optional[str] = None,
        numsel: Optional[int] = None,
        cutoff: Optional[float] = None,
    ) -> Any:
        """PUT /search/space/{spacename}/version/{version}/smiles"""
        path = f"/search/space/{_seg(spacename)}/version/{_seg(version)}"
        if search_name:
            path += f"/searchName/{_seg(search_name)}"
        path += "/smiles"
        data: Dict[str, str] = {"SMILES": smiles}
        if name:
            data["name"] = name
        params: Dict[str, Any] = {}
        if metric:
            params["metric"] = metric
        if numsel is not None:
            params["numsel"] = numsel
        if cutoff is not None:
            params["cutoff"] = cutoff
        return await self._request("PUT", path, data=data, params=params or None)

    async def search_smarts(
        self,
        spacename: str,
        version: int,
        smarts: str,
        search_name: Optional[str] = None,
        metric: Optional[str] = None,
        numsel: Optional[int] = None,
        cutoff: Optional[float] = None,
    ) -> Any:
        """PUT /search/space/{spacename}/version/{version}/smarts"""
        path = f"/search/space/{_seg(spacename)}/version/{_seg(version)}"
        if search_name:
            path += f"/searchName/{_seg(search_name)}"
        path += "/smarts"
        data: Dict[str, str] = {"SMARTS": smarts}
        params: Dict[str, Any] = {}
        if metric:
            params["metric"] = metric
        if numsel is not None:
            params["numsel"] = numsel
        if cutoff is not None:
            params["cutoff"] = cutoff
        return await self._request("PUT", path, data=data, params=params or None)

    async def get_search_result(self, search_name: str) -> Any:
        """GET /smanage/search/{searchName}"""
        return await self._request("GET", f"/smanage/search/{_seg(search_name)}")

    async def get_search_result_toxhub(self, search_name: str) -> Any:
        """GET /smanage/search/{searchName}/TH"""
        return await self._request("GET", f"/smanage/search/{_seg(search_name)}/TH")

    # ──────────────────────────────────────────────
    # Collections
    # ──────────────────────────────────────────────

    async def list_collections(self) -> Any:
        """GET /manage/collections"""
        return await self._request("GET", "/manage/collections")

    async def update_collection(
        self,
        name: str,
        endpoints: List[str],
        versions: List[int],
    ) -> Any:
        """PUT /manage/collection/{nameCollection}"""
        return await self._request(
            "PUT",
            f"/manage/collection/{_seg(name)}",
            data={
                "endpoints": json.dumps(endpoints),
                "versions": json.dumps(versions),
            },
        )

    async def delete_collection(self, name: str) -> Any:
        """DELETE /manage/collection/{nameCollection}"""
        return await self._request("DELETE", f"/manage/collection/{_seg(name)}")

    # ──────────────────────────────────────────────
    # Baskets
    # ──────────────────────────────────────────────

    async def list_baskets(self) -> Any:
        """GET /manage/baskets"""
        return await self._request("GET", "/manage/baskets")

    async def add_to_basket(self, data: Optional[Dict[str, Any]] = None) -> Any:
        """POST /manage/basket/add"""
        return await self._request("POST", "/manage/basket/add", data=data)

    async def get_basket_item(self, item: str) -> Any:
        """GET /manage/basket/{item}"""
        return await self._request("GET", f"/manage/basket/{_seg(item)}")

    async def manage_basket_item(self, item: str, data: Optional[Dict[str, Any]] = None) -> Any:
        """POST /manage/basket/{item}"""
        return await self._request("POST", f"/manage/basket/{_seg(item)}", data=data)

    # ──────────────────────────────────────────────
    # Configuration
    # ──────────────────────────────────────────────

    async def get_configuration(self) -> Any:
        """GET /manage/configuration"""
        return await self._request("GET", "/manage/configuration")

    async def set_configuration(self, newpath: str) -> Any:
        """POST /manage/configuration"""
        return await self._request(
            "POST", "/manage/configuration", data={"newpath": newpath}
        )

    # ──────────────────────────────────────────────
    # Verification
    # ──────────────────────────────────────────────

    async def get_model_verification(self, modelname: str, version: int) -> Any:
        """GET /verification/verification/{modelname}/{version}"""
        return await self._request(
            "GET", f"/verification/verification/{_seg(modelname)}/{_seg(version)}"
        )

    async def create_model_verification(self, modelname: str, version: int) -> Any:
        """POST /verification/verification/{modelname}/{version}"""
        return await self._request(
            "POST", f"/verification/verification/{_seg(modelname)}/{_seg(version)}"
        )

    async def delete_model_verification(self, modelname: str, version: int) -> Any:
        """DELETE /verification/verification/{modelname}/{version}"""
        return await self._request(
            "DELETE", f"/verification/verification/{_seg(modelname)}/{_seg(version)}"
        )

    async def generate_verification_report(
        self, verification_name: str, verificator_name: str
    ) -> Any:
        """POST /verification/report/{verificationname}/{verificatorname}"""
        return await self._request(
            "POST",
            f"/verification/report/{_seg(verification_name)}/{_seg(verificator_name)}",
        )

    async def sign_verification_report(
        self, verificator_name: str, nreport: str
    ) -> Any:
        """POST /verification/sign/{verificatorname}/{nreport}"""
        return await self._request(
            "POST",
            f"/verification/sign/{_seg(verificator_name)}/{_seg(nreport)}",
        )

    # ──────────────────────────────────────────────
    # API spec
    # ──────────────────────────────────────────────

    async def get_api_spec(self) -> Any:
        """GET /api — Returns the API definition file."""
        return await self._request("GET", "/api")
