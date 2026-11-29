#!/usr/bin/env python3
"""
WireBus Module & Script Logo Generator + Upstream Repository Logo Inheritance Engine
====================================================================================
1. Generates a unique, domain-accurate 512x512 SVG logo for EVERY WireBus module (01-31)
   matching the official WireBus dark-slate + energy-accent visual language:
     - modules/<module-id>/logo.svg
     - assets/logos/modules/<module-id>.svg
2. Implements Upstream Repository Logo Inheritance for scripts in examples/, vendor-drivers/,
   and scripts/:
     - If a script originates from an initial open-source GitHub repository, WireBus inherits
       its upstream repository logo into assets/logos/upstream/<slug>.{svg,png} (sanitized
       for SVG XSS and size-capped at 512 KB).
     - If a script has no upstream repository logo (or is WireBus-native), WireBus generates
       a bespoke custom SVG logo specifically depicting that script's functionality into
       assets/logos/scripts/<script_stem>.svg.
3. Publishes the unified machine-readable index at assets/logos/logo_registry.json.

Usage:
  python3 scripts/wirebus_logos.py generate
  python3 scripts/wirebus_logos.py sync-upstream
  python3 scripts/wirebus_logos.py resolve <module_or_script_name> [--json]
  python3 scripts/wirebus_logos.py audit
"""

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULES_DIR = REPO_ROOT / "modules"
EXAMPLES_DIR = REPO_ROOT / "examples"
DRIVERS_DIR = REPO_ROOT / "vendor-drivers"
SCRIPTS_DIR = REPO_ROOT / "scripts"
LOGOS_ROOT = REPO_ROOT / "assets" / "logos"
MOD_LOGOS_DIR = LOGOS_ROOT / "modules"
SCRIPT_LOGOS_DIR = LOGOS_ROOT / "scripts"
UPSTREAM_LOGOS_DIR = LOGOS_ROOT / "upstream"
REGISTRY_PATH = LOGOS_ROOT / "logo_registry.json"

MAX_UPSTREAM_LOGO_BYTES = 512 * 1024
ALLOWED_UPSTREAM_HOSTS = (
    "https://raw.githubusercontent.com/",
    "https://avatars.githubusercontent.com/",
)
SVG_DANGEROUS_RE = re.compile(r"<\s*script\b|javascript:|on[a-z]+\s*=", re.IGNORECASE)


# ---------------------------------------------------------------------------
# 1. Domain Vector Emblems (positioned in 512x512 canvas, center ~256,236)
# ---------------------------------------------------------------------------
EMBLEMS: Dict[str, str] = {
    "solar": (
        '<circle cx="196" cy="170" r="36" fill="url(#accentB)"/>'
        '<path d="M196 112v14M196 214v14M138 170h14M240 170h14M155 129l10 10M227 201l10 10M237 129l-10 10M165 201l-10 10" stroke="url(#accentB)" stroke-width="8" stroke-linecap="round"/>'
        '<polygon points="150,330 220,235 375,235 330,330" fill="url(#accentA)" fill-opacity="0.22" stroke="url(#accentA)" stroke-width="10" stroke-linejoin="round"/>'
        '<path d="M185 282h168M256 235l-40 95M314 235l-40 95" stroke="url(#accentA)" stroke-width="6" opacity="0.85"/>'
    ),
    "wind": (
        '<path d="M244 352 L252 215 L260 215 L268 352 Z" fill="url(#accentA)" opacity="0.9"/>'
        '<g transform="translate(256,210)">'
        '<path d="M0 0 C-10 -38 -7 -88 0 -104 C7 -88 10 -38 0 0 Z" fill="url(#accentA)"/>'
        '<path d="M0 0 C-10 -38 -7 -88 0 -104 C7 -88 10 -38 0 0 Z" fill="url(#accentA)" transform="rotate(120)"/>'
        '<path d="M0 0 C-10 -38 -7 -88 0 -104 C7 -88 10 -38 0 0 Z" fill="url(#accentA)" transform="rotate(240)"/>'
        '<circle cx="0" cy="0" r="13" fill="url(#accentB)"/>'
        '</g>'
        '<path d="M112 185 Q150 170 185 185 M120 225 Q158 212 190 225" fill="none" stroke="url(#accentB)" stroke-width="7" stroke-linecap="round" opacity="0.8"/>'
    ),
    "microgrid": (
        '<path d="M164 168 L256 132 L348 168 L322 296 L190 296 Z" fill="none" stroke="url(#accentA)" stroke-width="8" opacity="0.75"/>'
        '<path d="M164 168 L322 296 M348 168 L190 296 M256 132 L256 236" stroke="url(#accentB)" stroke-width="6" opacity="0.65"/>'
        '<circle cx="256" cy="132" r="20" fill="url(#accentA)"/><circle cx="164" cy="168" r="18" fill="url(#accentB)"/>'
        '<circle cx="348" cy="168" r="18" fill="url(#accentB)"/><circle cx="190" cy="296" r="18" fill="url(#accentA)"/>'
        '<circle cx="322" cy="296" r="18" fill="url(#accentA)"/><circle cx="256" cy="236" r="24" fill="#0D1417" stroke="url(#accentB)" stroke-width="8"/>'
        '<path d="M258 220 L245 238 H257 L253 254 L268 234 H256 Z" fill="url(#accentB)"/>'
    ),
    "battery": (
        '<rect x="160" y="146" width="192" height="196" rx="22" fill="url(#accentA)" fill-opacity="0.14" stroke="url(#accentA)" stroke-width="11"/>'
        '<rect x="216" y="120" width="80" height="24" rx="8" fill="url(#accentA)"/>'
        '<rect x="184" y="286" width="144" height="32" rx="8" fill="url(#accentA)"/>'
        '<rect x="184" y="242" width="144" height="32" rx="8" fill="url(#accentA)" opacity="0.82"/>'
        '<rect x="184" y="198" width="144" height="32" rx="8" fill="url(#accentB)" opacity="0.9"/>'
        '<path d="M262 158 L234 218 H256 L246 270 L282 204 H258 Z" fill="#0D1417" stroke="#F8FAFC" stroke-width="4" stroke-linejoin="round"/>'
    ),
    "building": (
        '<rect x="158" y="140" width="196" height="206" rx="14" fill="url(#accentA)" fill-opacity="0.15" stroke="url(#accentA)" stroke-width="10"/>'
        '<rect x="190" y="172" width="38" height="34" rx="5" fill="url(#accentB)"/>'
        '<rect x="284" y="172" width="38" height="34" rx="5" fill="url(#accentB)"/>'
        '<rect x="190" y="226" width="38" height="34" rx="5" fill="url(#accentA)"/>'
        '<rect x="284" y="226" width="38" height="34" rx="5" fill="url(#accentA)"/>'
        '<rect x="234" y="282" width="44" height="64" rx="6" fill="url(#accentB)"/>'
        '<path d="M122 195 Q138 175 122 155 M390 195 Q374 175 390 155" fill="none" stroke="url(#accentB)" stroke-width="8" stroke-linecap="round"/>'
    ),
    "scada": (
        '<rect x="124" y="142" width="264" height="170" rx="18" fill="url(#accentA)" fill-opacity="0.12" stroke="url(#accentA)" stroke-width="10"/>'
        '<polyline points="146,244 184,244 206,184 234,274 264,196 292,238 322,208 364,208" fill="none" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'
        '<ellipse cx="256" cy="340" rx="76" ry="16" fill="none" stroke="url(#accentA)" stroke-width="8"/>'
        '<path d="M256 312 V340" stroke="url(#accentA)" stroke-width="10"/>'
    ),
    "electronics": (
        '<rect x="184" y="168" width="144" height="144" rx="18" fill="url(#accentA)" fill-opacity="0.18" stroke="url(#accentA)" stroke-width="10"/>'
        '<path d="M214 132v36M256 132v36M298 132v36M214 312v36M256 312v36M298 312v36M148 202h36M148 240h36M148 278h36M328 202h36M328 240h36M328 278h36" stroke="url(#accentB)" stroke-width="9" stroke-linecap="round"/>'
        '<path d="M210 242 C216 216 232 216 238 242 C244 216 260 216 266 242 C272 216 288 216 294 242" fill="none" stroke="url(#accentB)" stroke-width="9" stroke-linecap="round"/>'
    ),
    "simulation": (
        '<path d="M134 326 H378 M148 136 V340" stroke="url(#accentA)" stroke-width="8" stroke-linecap="round" opacity="0.65"/>'
        '<path d="M148 240 C172 135 202 135 224 240 C244 315 268 315 290 240 C310 185 334 195 368 238" fill="none" stroke="url(#accentB)" stroke-width="11" stroke-linecap="round"/>'
        '<circle cx="224" cy="240" r="10" fill="url(#accentA)"/><circle cx="290" cy="240" r="10" fill="url(#accentA)"/>'
    ),
    "gis": (
        '<ellipse cx="256" cy="306" rx="126" ry="38" fill="none" stroke="url(#accentA)" stroke-width="8" opacity="0.5"/>'
        '<ellipse cx="256" cy="306" rx="82" ry="22" fill="none" stroke="url(#accentA)" stroke-width="7" opacity="0.8"/>'
        '<path d="M256 124 C208 124 176 160 176 204 C176 258 256 312 256 312 C256 312 336 258 336 204 C336 160 304 124 256 124 Z" fill="url(#accentB)" fill-opacity="0.22" stroke="url(#accentB)" stroke-width="10"/>'
        '<circle cx="256" cy="200" r="28" fill="url(#accentA)"/>'
    ),
    "lf_energy": (
        '<circle cx="256" cy="236" r="104" fill="none" stroke="url(#accentA)" stroke-width="12" stroke-dasharray="110 26"/>'
        '<path d="M256 154 V318 M194 218 H318 M212 268 H300" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round"/>'
        '<circle cx="256" cy="154" r="16" fill="url(#accentB)"/><circle cx="194" cy="218" r="14" fill="url(#accentA)"/><circle cx="318" cy="218" r="14" fill="url(#accentA)"/>'
    ),
    "ev": (
        '<rect x="148" y="156" width="136" height="184" rx="20" fill="url(#accentA)" fill-opacity="0.16" stroke="url(#accentA)" stroke-width="10"/>'
        '<path d="M222 192 L194 248 H216 L208 296 L246 234 H222 Z" fill="url(#accentB)"/>'
        '<path d="M284 216 H324 C346 216 356 230 356 252 V298 C356 320 340 330 320 330 H284" fill="none" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round"/>'
        '<rect x="336" y="168" width="40" height="44" rx="10" fill="url(#accentA)"/>'
        '<path d="M348 150 V168 M364 150 V168" stroke="url(#accentB)" stroke-width="8" stroke-linecap="round"/>'
    ),
    "datascience": (
        '<rect x="148" y="256" width="32" height="82" rx="6" fill="url(#accentA)"/>'
        '<rect x="198" y="206" width="32" height="132" rx="6" fill="url(#accentA)" opacity="0.88"/>'
        '<rect x="248" y="152" width="32" height="186" rx="6" fill="url(#accentB)"/>'
        '<rect x="298" y="216" width="32" height="122" rx="6" fill="url(#accentA)" opacity="0.88"/>'
        '<rect x="348" y="268" width="32" height="70" rx="6" fill="url(#accentA)"/>'
        '<path d="M136 276 Q256 112 376 276" fill="none" stroke="url(#accentB)" stroke-width="8" stroke-dasharray="14 10"/>'
    ),
    "finance": (
        '<path d="M140 326 H374" stroke="url(#accentA)" stroke-width="9" stroke-linecap="round"/>'
        '<rect x="158" y="264" width="36" height="62" rx="6" fill="url(#accentA)" opacity="0.7"/>'
        '<rect x="218" y="220" width="36" height="106" rx="6" fill="url(#accentA)" opacity="0.88"/>'
        '<rect x="278" y="176" width="36" height="150" rx="6" fill="url(#accentB)"/>'
        '<polyline points="154,236 226,188 286,198 352,136" fill="none" stroke="url(#accentB)" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>'
        '<polyline points="324,136 354,136 354,166" fill="none" stroke="url(#accentB)" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "carbon": (
        '<path d="M174 316 C168 206 238 136 348 138 C346 248 276 318 174 316 Z" fill="url(#accentA)" fill-opacity="0.22" stroke="url(#accentA)" stroke-width="11" stroke-linejoin="round"/>'
        '<path d="M158 334 C216 276 266 226 322 164" fill="none" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round"/>'
        '<circle cx="316" cy="290" r="34" fill="#0D1417" stroke="url(#accentB)" stroke-width="8"/>'
        '<text x="316" y="299" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="24" fill="#F8FAFC">CO2</text>'
    ),
    "resilience": (
        '<path d="M256 122 L354 162 V246 C354 304 312 342 256 362 C200 342 158 304 158 246 V162 Z" fill="url(#accentA)" fill-opacity="0.18" stroke="url(#accentA)" stroke-width="11" stroke-linejoin="round"/>'
        '<path d="M266 176 L224 246 H254 L242 308 L294 230 H262 Z" fill="url(#accentB)"/>'
    ),
    "modeling": (
        '<polygon points="146,326 146,258 214,226 286,184 366,144 366,326" fill="url(#accentA)" fill-opacity="0.25" stroke="url(#accentA)" stroke-width="9" stroke-linejoin="round"/>'
        '<polygon points="146,326 146,288 214,268 286,238 366,214 366,326" fill="url(#accentB)" fill-opacity="0.35" stroke="url(#accentB)" stroke-width="8" stroke-linejoin="round"/>'
        '<line x1="214" y1="146" x2="214" y2="326" stroke="#94A3B8" stroke-width="4" stroke-dasharray="8 8"/>'
        '<line x1="286" y1="146" x2="286" y2="326" stroke="#94A3B8" stroke-width="4" stroke-dasharray="8 8"/>'
    ),
    "hydrogen": (
        '<circle cx="196" cy="236" r="56" fill="url(#accentA)" fill-opacity="0.2" stroke="url(#accentA)" stroke-width="11"/>'
        '<circle cx="316" cy="236" r="56" fill="url(#accentB)" fill-opacity="0.2" stroke="url(#accentB)" stroke-width="11"/>'
        '<line x1="244" y1="224" x2="268" y2="224" stroke="#F8FAFC" stroke-width="9" stroke-linecap="round"/>'
        '<line x1="244" y1="248" x2="268" y2="248" stroke="#F8FAFC" stroke-width="9" stroke-linecap="round"/>'
        '<text x="196" y="248" text-anchor="middle" font-family="Inter,sans-serif" font-weight="900" font-size="40" fill="#F8FAFC">H</text>'
        '<text x="316" y="248" text-anchor="middle" font-family="Inter,sans-serif" font-weight="900" font-size="40" fill="#F8FAFC">H</text>'
    ),
    "vpp": (
        '<path d="M174 222 C148 222 134 202 142 180 C150 158 176 154 190 162 C202 132 246 124 274 146 C306 138 344 160 344 192 C368 196 376 222 350 232 H174 Z" fill="url(#accentA)" fill-opacity="0.2" stroke="url(#accentA)" stroke-width="10" stroke-linejoin="round"/>'
        '<path d="M188 232 V296 M256 232 V312 M324 232 V296" stroke="url(#accentB)" stroke-width="8" stroke-linecap="round"/>'
        '<circle cx="188" cy="306" r="18" fill="url(#accentB)"/><circle cx="256" cy="322" r="20" fill="url(#accentA)"/><circle cx="324" cy="306" r="18" fill="url(#accentB)"/>'
    ),
    "hydro_geo": (
        '<path d="M138 268 Q178 232 218 268 T298 268 T374 268" fill="none" stroke="url(#accentA)" stroke-width="11" stroke-linecap="round"/>'
        '<path d="M138 312 Q178 276 218 312 T298 312 T374 312" fill="none" stroke="url(#accentA)" stroke-width="9" stroke-linecap="round" opacity="0.7"/>'
        '<path d="M256 126 C214 176 202 204 202 222 C202 252 226 274 256 274 C286 274 310 252 310 222 C310 204 298 176 256 126 Z" fill="url(#accentB)" fill-opacity="0.24" stroke="url(#accentB)" stroke-width="10"/>'
    ),
    "cyber": (
        '<path d="M256 120 L352 158 V238 C352 298 310 338 256 358 C202 338 160 298 160 238 V158 Z" fill="url(#accentA)" fill-opacity="0.16" stroke="url(#accentA)" stroke-width="10"/>'
        '<rect x="218" y="226" width="76" height="66" rx="12" fill="url(#accentB)"/>'
        '<path d="M232 226 V202 C232 186 244 176 256 176 C268 176 280 186 280 202 V226" fill="none" stroke="url(#accentB)" stroke-width="11" stroke-linecap="round"/>'
        '<circle cx="256" cy="258" r="9" fill="#0D1417"/>'
    ),
    "sector_coupled": (
        '<circle cx="256" cy="176" r="46" fill="url(#accentA)" fill-opacity="0.22" stroke="url(#accentA)" stroke-width="10"/>'
        '<circle cx="196" cy="282" r="46" fill="url(#accentB)" fill-opacity="0.22" stroke="url(#accentB)" stroke-width="10"/>'
        '<circle cx="316" cy="282" r="46" fill="#38BDF8" fill-opacity="0.22" stroke="#38BDF8" stroke-width="10"/>'
        '<circle cx="256" cy="246" r="14" fill="#F8FAFC"/>'
    ),
    "wake_pv": (
        '<path d="M144 236 L364 152 L364 320 Z" fill="url(#accentA)" fill-opacity="0.16" stroke="url(#accentA)" stroke-width="9" stroke-linejoin="round"/>'
        '<path d="M174 236 H344" stroke="url(#accentB)" stroke-width="7" stroke-dasharray="14 12" stroke-linecap="round"/>'
        '<circle cx="144" cy="236" r="20" fill="url(#accentB)"/>'
        '<polyline points="240,264 268,290 326,210" fill="none" stroke="#4CE293" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "nilm_mpc": (
        '<rect x="140" y="148" width="232" height="184" rx="20" fill="url(#accentA)" fill-opacity="0.12" stroke="url(#accentA)" stroke-width="10"/>'
        '<polyline points="164,210 198,210 198,176 244,176 244,210 348,210" fill="none" stroke="url(#accentB)" stroke-width="9" stroke-linejoin="round"/>'
        '<polyline points="164,284 224,284 224,248 294,248 294,284 348,284" fill="none" stroke="url(#accentA)" stroke-width="9" stroke-linejoin="round"/>'
    ),
    "restoration": (
        '<path d="M332 184 A96 96 0 1 0 346 266" fill="none" stroke="url(#accentA)" stroke-width="12" stroke-linecap="round"/>'
        '<polyline points="304,186 336,188 338,154" fill="none" stroke="url(#accentA)" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M264 182 L226 244 H254 L244 298 L292 228 H262 Z" fill="url(#accentB)"/>'
    ),
    "lca": (
        '<circle cx="256" cy="236" r="92" fill="none" stroke="url(#accentA)" stroke-width="12" stroke-dasharray="148 44"/>'
        '<polygon points="348,210 368,246 330,244" fill="url(#accentA)"/>'
        '<polygon points="164,262 144,226 182,228" fill="url(#accentB)"/>'
        '<rect x="218" y="198" width="76" height="76" rx="10" fill="url(#accentB)" fill-opacity="0.25" stroke="url(#accentB)" stroke-width="8"/>'
        '<path d="M218 236 H294 M256 198 V274" stroke="url(#accentB)" stroke-width="6"/>'
    ),
    "security_supply": (
        '<polygon points="256,126 350,180 350,292 256,346 162,292 162,180" fill="url(#accentA)" fill-opacity="0.16" stroke="url(#accentA)" stroke-width="10" stroke-linejoin="round"/>'
        '<circle cx="256" cy="236" r="54" fill="none" stroke="url(#accentB)" stroke-width="7" opacity="0.8"/>'
        '<line x1="256" y1="236" x2="296" y2="196" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round"/>'
        '<circle cx="256" cy="236" r="12" fill="url(#accentB)"/>'
    ),
    "home_nem": (
        '<polygon points="256,128 364,212 364,336 148,336 148,212" fill="url(#accentA)" fill-opacity="0.15" stroke="url(#accentA)" stroke-width="10" stroke-linejoin="round"/>'
        '<path d="M196 248 H316 M292 226 L318 248 L292 270" fill="none" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M316 296 H196 M220 274 L194 296 L220 318" fill="none" stroke="url(#accentA)" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "markets": (
        '<line x1="176" y1="176" x2="176" y2="306" stroke="url(#accentA)" stroke-width="6"/><rect x="160" y="212" width="32" height="64" rx="5" fill="url(#accentA)"/>'
        '<line x1="230" y1="156" x2="230" y2="290" stroke="url(#accentB)" stroke-width="6"/><rect x="214" y="184" width="32" height="72" rx="5" fill="url(#accentB)"/>'
        '<line x1="284" y1="192" x2="284" y2="322" stroke="url(#accentA)" stroke-width="6"/><rect x="268" y="220" width="32" height="68" rx="5" fill="url(#accentA)"/>'
        '<line x1="338" y1="138" x2="338" y2="274" stroke="url(#accentB)" stroke-width="6"/><rect x="322" y="162" width="32" height="82" rx="5" fill="url(#accentB)"/>'
    ),
    "district_heat": (
        '<path d="M150 184 H314 C344 184 362 204 362 232 C362 260 344 280 314 280 H198" fill="none" stroke="url(#accentA)" stroke-width="16" stroke-linecap="round"/>'
        '<path d="M362 324 H198 C168 324 150 304 150 276 C150 248 168 228 198 228 H314" fill="none" stroke="url(#accentB)" stroke-width="12" stroke-linecap="round" opacity="0.85"/>'
        '<circle cx="150" cy="184" r="14" fill="#F8FAFC"/><circle cx="362" cy="324" r="14" fill="#F8FAFC"/>'
    ),
    "ai_forecast": (
        '<path d="M152 174 L256 150 L360 194 M152 240 L256 236 L360 250 M152 306 L256 320 L360 296 M152 174 L256 236 L360 296 M152 306 L256 236 L360 194" stroke="url(#accentA)" stroke-width="6" opacity="0.7"/>'
        '<circle cx="152" cy="174" r="16" fill="url(#accentA)"/><circle cx="152" cy="240" r="16" fill="url(#accentA)"/><circle cx="152" cy="306" r="16" fill="url(#accentA)"/>'
        '<circle cx="256" cy="150" r="18" fill="url(#accentB)"/><circle cx="256" cy="236" r="22" fill="url(#accentB)"/><circle cx="256" cy="320" r="18" fill="url(#accentB)"/>'
        '<circle cx="360" cy="194" r="16" fill="url(#accentA)"/><circle cx="360" cy="250" r="16" fill="url(#accentA)"/><circle cx="360" cy="296" r="16" fill="url(#accentA)"/>'
    ),
    "protocols": (
        '<circle cx="256" cy="236" r="34" fill="url(#accentA)" fill-opacity="0.25" stroke="url(#accentA)" stroke-width="10"/>'
        '<circle cx="256" cy="236" r="12" fill="url(#accentB)"/>'
        '<path d="M256 144 V202 M256 270 V328 M164 236 H222 M290 236 H348 M188 168 L230 210 M282 262 L324 304 M324 168 L282 210 M230 262 L188 304" stroke="url(#accentA)" stroke-width="8" stroke-linecap="round"/>'
        '<circle cx="256" cy="136" r="15" fill="url(#accentB)"/><circle cx="256" cy="336" r="15" fill="url(#accentB)"/>'
        '<circle cx="156" cy="236" r="15" fill="url(#accentB)"/><circle cx="356" cy="236" r="15" fill="url(#accentB)"/>'
        '<circle cx="182" cy="162" r="13" fill="url(#accentA)"/><circle cx="330" cy="310" r="13" fill="url(#accentA)"/>'
        '<circle cx="330" cy="162" r="13" fill="url(#accentA)"/><circle cx="182" cy="310" r="13" fill="url(#accentA)"/>'
    ),
    "cli": (
        '<rect x="130" y="148" width="252" height="176" rx="22" fill="url(#accentA)" fill-opacity="0.14" stroke="url(#accentA)" stroke-width="10"/>'
        '<polyline points="168,208 212,240 168,272" fill="none" stroke="url(#accentB)" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>'
        '<line x1="230" y1="272" x2="328" y2="272" stroke="url(#accentB)" stroke-width="12" stroke-linecap="round"/>'
    ),
    "bus": (
        '<line x1="142" y1="236" x2="370" y2="236" stroke="url(#accentA)" stroke-width="14" stroke-linecap="round"/>'
        '<path d="M188 168 V236 M256 236 V308 M324 168 V236" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round"/>'
        '<circle cx="188" cy="158" r="18" fill="url(#accentB)"/><circle cx="256" cy="318" r="18" fill="url(#accentB)"/><circle cx="324" cy="158" r="18" fill="url(#accentB)"/>'
    ),
    "driver": (
        '<rect x="148" y="160" width="216" height="152" rx="18" fill="url(#accentA)" fill-opacity="0.18" stroke="url(#accentA)" stroke-width="10"/>'
        '<circle cx="204" cy="236" r="28" fill="none" stroke="url(#accentB)" stroke-width="10"/>'
        '<path d="M254 212 H334 M254 236 H318 M254 260 H334" stroke="url(#accentB)" stroke-width="10" stroke-linecap="round"/>'
    ),
    "governance": (
        '<path d="M256 124 L350 164 V242 C350 300 310 338 256 358 C202 338 162 300 162 242 V164 Z" fill="url(#accentA)" fill-opacity="0.16" stroke="url(#accentA)" stroke-width="10"/>'
        '<polyline points="208,242 242,276 308,204" fill="none" stroke="url(#accentB)" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
}


# ---------------------------------------------------------------------------
# 2. All 31 Module Visual Profiles (Badge, Title, Palette, Domain Emblem)
# ---------------------------------------------------------------------------
MODULE_VISUALS: Dict[str, Tuple[str, str, str, str, str]] = {
    # module_id: (short_label, emblem_key, color_a, color_b, subtitle)
    "01-solar-pv": ("SOLAR PV", "solar", "#38BDF8", "#FBBF24", "IRRADIANCE & POA"),
    "02-wind-energy": ("WIND ENERGY", "wind", "#4CE293", "#38BDF8", "AERODYNAMICS & AEP"),
    "03-microgrid-energy-systems": ("MICROGRID", "microgrid", "#38BDF8", "#4CE293", "DC-OPF & DISPATCH"),
    "04-battery-storage": ("BESS STORAGE", "battery", "#10B981", "#FBBF24", "ECM & SEI AGING"),
    "05-building-energy": ("BUILDING", "building", "#FB923C", "#FBBF24", "THERMAL & ASHRAE"),
    "06-monitoring-scada-iot": ("SCADA & IOT", "scada", "#38BDF8", "#4CE293", "SQL TELEMETRY"),
    "07-cad-electronics-design": ("CAD & SPICE", "electronics", "#F59E0B", "#38BDF8", "POWER ELECTRONICS"),
    "08-simulation-framework": ("SIMULATION", "simulation", "#A78BFA", "#38BDF8", "ODE & EIGENVALUES"),
    "09-gis-spatial": ("GIS SPATIAL", "gis", "#10B981", "#2DD4BF", "DEM SOLAR SITING"),
    "10-lf-energy-projects": ("LF ENERGY", "lf_energy", "#3B82F6", "#4CE293", "FEEDER & OPENSTEF"),
    "11-ev-charging": ("EV CHARGING", "ev", "#4CE293", "#FACC15", "OCPP & V2G DEPOT"),
    "12-data-science-base": ("DATA SCIENCE", "datascience", "#818CF8", "#38BDF8", "FFT & ANALYTICS"),
    "13-energy-finance-economics": ("FINANCE", "finance", "#FBBF24", "#4CE293", "LCOE, IRR & DSCR"),
    "14-carbon-accounting-energy-efficiency": ("CARBON GHG", "carbon", "#22C55E", "#A3E635", "SCOPE 1-3 & M&V"),
    "15-energy-resilience": ("RESILIENCE", "resilience", "#10B981", "#FBBF24", "CVAR & OUTAGE LP"),
    "16-energy-system-modeling": ("MACRO MODEL", "modeling", "#38BDF8", "#818CF8", "TIMES-OS CAPACITY"),
    "17-hydrogen-sector-coupling": ("HYDROGEN H2", "hydrogen", "#06B6D4", "#4CE293", "PEM & E-FUELS"),
    "18-demand-response-vpp": ("VPP & DR", "vpp", "#A78BFA", "#4CE293", "OPENADR & FFR"),
    "19-hydro-geothermal-marine": ("HYDRO & GEO", "hydro_geo", "#38BDF8", "#FB923C", "WATER & MARINE"),
    "20-grid-cybersecurity-ot-ops": ("OT CYBERSEC", "cyber", "#F43F5E", "#FBBF24", "IEC 62443 & ZEEK"),
    "21-sector-coupled-energy-systems": ("SECTOR COUPLE", "sector_coupled", "#4CE293", "#FB923C", "POWER+HEAT+BESS"),
    "22-renewable-wake-pv-diagnostics": ("WAKE & PV QA", "wake_pv", "#38BDF8", "#FBBF24", "FLORIS & RDTOOLS"),
    "23-energy-efficiency-nilm-mpc": ("NILM & MPC", "nilm_mpc", "#2DD4BF", "#FBBF24", "DISAGGREGATION"),
    "24-grid-restoration-resilience": ("RESTORATION", "restoration", "#F59E0B", "#4CE293", "N-2 BLACK START"),
    "25-energy-sustainability-lca": ("MATRIX LCA", "lca", "#22C55E", "#2DD4BF", "LEONTIEF IMPACT"),
    "26-energy-security-supply-ics": ("ICS SECURITY", "security_supply", "#FB7185", "#FBBF24", "HHI & ATT&CK ICS"),
    "27-home-energy-net-metering": ("HOME & NEM", "home_nem", "#FBBF24", "#4CE293", "OBIS & NET BILLING"),
    "28-energy-markets-bess-stacking": ("MARKETS", "markets", "#FBBF24", "#A78BFA", "LMP & REG STACK"),
    "29-district-heating-thermal-storage": ("DISTRICT HEAT", "district_heat", "#FB923C", "#EF4444", "4GDH & TES"),
    "30-energy-ai-forecasting-diagnostics": ("ENERGY AI", "ai_forecast", "#C084FC", "#38BDF8", "QUANTILE & FAULTS"),
    "31-modern-protocols-connectivity": ("PROTOCOLS", "protocols", "#38BDF8", "#4CE293", "HAL, MQTT & HART"),
}


# ---------------------------------------------------------------------------
# 3. Script -> Initial Upstream Repository Inheritance Mapping
# ---------------------------------------------------------------------------
UPSTREAM_SCRIPT_REPOS: Dict[str, Dict[str, Any]] = {
    "examples/pvlib_irradiance.py": {
        "repo": "pvlib/pvlib-python",
        "owner": "pvlib",
        "candidates": [
            "https://raw.githubusercontent.com/pvlib/pvlib-python/main/docs/sphinx/source/_images/pvlib_logo_horiz.png",
            "https://avatars.githubusercontent.com/u/11547281?v=4",
        ],
        "fallback": ("PVLIB SOLAR", "solar", "#38BDF8", "#FBBF24", "IRRADIANCE MODEL"),
    },
    "examples/openfast_wind_simulation.py": {
        "repo": "OpenFAST/openfast",
        "owner": "OpenFAST",
        "candidates": [
            "https://avatars.githubusercontent.com/u/27975303?v=4",
        ],
        "fallback": ("OPENFAST", "wind", "#4CE293", "#38BDF8", "WIND TURBINE SIM"),
    },
    "examples/continuum_wind_resource_assessment.py": {
        "repo": "One-Source-Energy-Solutions/Continuum",
        "owner": "One-Source-Energy-Solutions",
        "candidates": [
            "https://raw.githubusercontent.com/One-Source-Energy-Solutions/Continuum/main/Continuum/Properties/Continuum%20full%20logo.png",
            "https://raw.githubusercontent.com/One-Source-Energy-Solutions/Continuum/master/Continuum/Properties/Continuum%20full%20logo.png",
            "https://avatars.githubusercontent.com/One-Source-Energy-Solutions",
        ],
        "fallback": ("CONTINUUM", "wind", "#38BDF8", "#4CE293", "WIND RESOURCE WRA"),
    },
    "examples/pypsa_powerflow.py": {
        "repo": "PyPSA/PyPSA",
        "owner": "PyPSA",
        "candidates": [
            "https://raw.githubusercontent.com/PyPSA/PyPSA/master/doc/img/logo.svg",
            "https://avatars.githubusercontent.com/u/50016415?v=4",
        ],
        "fallback": ("PYPSA GRID", "microgrid", "#38BDF8", "#4CE293", "POWER FLOW OPF"),
    },
    "examples/pybamm_battery_degradation.py": {
        "repo": "pybamm-team/PyBaMM",
        "owner": "pybamm-team",
        "candidates": [
            "https://raw.githubusercontent.com/pybamm-team/PyBaMM/develop/docs/source/_static/images/pybamm_logo.svg",
            "https://avatars.githubusercontent.com/u/44502059?v=4",
        ],
        "fallback": ("PYBAMM BESS", "battery", "#10B981", "#FBBF24", "BATTERY AGING"),
    },
    "examples/duckdb_energy_analytics.py": {
        "repo": "duckdb/duckdb",
        "owner": "duckdb",
        "candidates": [
            "https://avatars.githubusercontent.com/u/82041362?v=4",
        ],
        "fallback": ("DUCKDB SQL", "scada", "#FBBF24", "#38BDF8", "ENERGY ANALYTICS"),
    },
    "examples/scada_modbus_client.py": {
        "repo": "pymodbus-dev/pymodbus",
        "owner": "pymodbus-dev",
        "candidates": [
            "https://avatars.githubusercontent.com/u/98623969?v=4",
        ],
        "fallback": ("PYMODBUS", "protocols", "#38BDF8", "#4CE293", "MODBUS CLIENT"),
    },
    "examples/resilient_stochastic_outage.py": {
        "repo": "resilient-project/resilient-project.github.io",
        "owner": "resilient-project",
        "candidates": [
            "https://avatars.githubusercontent.com/resilient-project",
        ],
        "fallback": ("RESILIENT", "resilience", "#10B981", "#FBBF24", "STOCHASTIC OUTAGE"),
    },
    "examples/times_os_capacity_expansion.py": {
        "repo": "etsap-TIMES/TIMES_model",
        "owner": "etsap-TIMES",
        "candidates": [
            "https://avatars.githubusercontent.com/etsap-TIMES",
        ],
        "fallback": ("TIMES-OS", "modeling", "#38BDF8", "#818CF8", "CAPACITY LP"),
    },
    "examples/vpp_openadr_dispatch.py": {
        "repo": "OpenLEADR/openleadr-python",
        "owner": "OpenLEADR",
        "candidates": [
            "https://avatars.githubusercontent.com/OpenLEADR",
        ],
        "fallback": ("OPENADR VPP", "vpp", "#A78BFA", "#4CE293", "DEMAND DISPATCH"),
    },
    "examples/hydrogen_lcoh_electrolyzer.py": {
        "repo": "NREL/HOPP",
        "owner": "NREL",
        "candidates": [
            "https://avatars.githubusercontent.com/NREL",
        ],
        "fallback": ("H2 LCOH", "hydrogen", "#06B6D4", "#4CE293", "ELECTROLYZER"),
    },
    "examples/home_smart_meter_bill_simulator.py": {
        "repo": "home-assistant/core",
        "owner": "home-assistant",
        "candidates": [
            "https://avatars.githubusercontent.com/home-assistant",
        ],
        "fallback": ("SMART METER", "home_nem", "#38BDF8", "#4CE293", "NET METERING"),
    },
    "vendor-drivers/victron_vrm_bridge.py": {
        "repo": "victronenergy/venus",
        "owner": "victronenergy",
        "candidates": [
            "https://avatars.githubusercontent.com/victronenergy",
        ],
        "fallback": ("VICTRON", "driver", "#38BDF8", "#FBBF24", "VE.DIRECT BRIDGE"),
    },
}

# Custom functional visuals for WireBus-native scripts & vendor drivers without upstream repo logos
CUSTOM_SCRIPT_VISUALS: Dict[str, Tuple[str, str, str, str, str]] = {
    "vendor-drivers/luxpower_cloud_client.py": ("LUXPOWER", "driver", "#FB923C", "#FBBF24", "MODBUS RTU"),
    "vendor-drivers/pylontech_bms_reader.py": ("PYLONTECH", "battery", "#10B981", "#38BDF8", "CANBUS BMS"),
    "vendor-drivers/siemens_s7_scada.py": ("SIEMENS S7", "scada", "#06B6D4", "#4CE293", "S7 DB10 SCADA"),
    "vendor-drivers/sma_fronius_drivers.py": ("SMA FRONIUS", "solar", "#38BDF8", "#FB923C", "SPEEDWIRE & API"),
    "vendor-drivers/vendor_registry.py": ("VENDOR SDK", "driver", "#A78BFA", "#4CE293", "DRIVER REGISTRY"),
    "scripts/wirebus_cli.py": ("WIREBUS CLI", "cli", "#4CE293", "#FBBF24", "ORCHESTRATOR"),
    "scripts/wirebus_bus.py": ("WIREBUS BUS", "bus", "#38BDF8", "#4CE293", "UNIVERSAL HAL"),
    "scripts/wirebus_connect.py": ("CONNECT", "protocols", "#38BDF8", "#FBBF24", "PORTS & BRIDGE"),
    "scripts/wirebus_workbench.py": ("WORKBENCH", "scada", "#38BDF8", "#A78BFA", "LOCALHOST UI"),
    "scripts/verify_before_push.py": ("VERIFY GATE", "governance", "#4CE293", "#FBBF24", "FINAL GATE CI"),
    "scripts/scada_health_check.py": ("SCADA AUDIT", "cyber", "#F43F5E", "#4CE293", "OT HEALTH CHECK"),
    "scripts/release_manager.py": ("RELEASE MGR", "modeling", "#818CF8", "#4CE293", "SEMVER ENGINE"),
    "scripts/configure_github_governance.py": ("GOVERNANCE", "governance", "#A78BFA", "#38BDF8", "BRANCH PROTECT"),
    "scripts/setup_github_features.py": ("GH SETUP", "protocols", "#38BDF8", "#4CE293", "REPO BOOTSTRAP"),
    "scripts/wirebus_logos.py": ("LOGO ENGINE", "ai_forecast", "#FBBF24", "#4CE293", "SVG & INHERIT"),
    "scripts/wirebus_open_data.py": ("OPEN DATA", "solar", "#38BDF8", "#FBBF24", "PVGIS & URDB"),
}


def render_svg_logo(
    badge: str,
    title: str,
    subtitle: str,
    emblem_key: str,
    color_a: str,
    color_b: str,
) -> str:
    """Renders a crisp, deterministic 512x512 WireBus-styled domain SVG logo."""
    emblem = EMBLEMS.get(emblem_key, EMBLEMS["cli"])
    safe_badge = html.escape(badge)
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512" role="img" aria-label="{safe_title}">
  <defs>
    <linearGradient id="bgCard" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B0E"/>
      <stop offset="55%" stop-color="#0D1417"/>
      <stop offset="100%" stop-color="#132026"/>
    </linearGradient>
    <linearGradient id="accentA" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{color_a}"/>
      <stop offset="100%" stop-color="{color_b}"/>
    </linearGradient>
    <linearGradient id="accentB" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{color_b}"/>
      <stop offset="100%" stop-color="{color_a}"/>
    </linearGradient>
    <pattern id="techGrid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{color_a}" stroke-width="1" stroke-opacity="0.07"/>
    </pattern>
  </defs>
  <rect x="8" y="8" width="496" height="496" rx="96" fill="url(#bgCard)" stroke="url(#accentA)" stroke-width="6"/>
  <rect x="16" y="16" width="480" height="480" rx="88" fill="url(#techGrid)"/>
  <rect x="44" y="42" width="108" height="40" rx="20" fill="{color_a}" fill-opacity="0.18" stroke="{color_a}" stroke-width="2.5"/>
  <text x="98" y="68" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-weight="800" font-size="20" fill="{color_a}" letter-spacing="1.5">{safe_badge}</text>
  <text x="466" y="68" text-anchor="end" font-family="Inter,system-ui,sans-serif" font-weight="700" font-size="16" fill="#64748B" letter-spacing="2">WIREBUS</text>
  <g>{emblem}</g>
  <text x="256" y="418" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-weight="800" font-size="34" fill="#F8FAFC" letter-spacing="2">{safe_title}</text>
  <text x="256" y="454" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-weight="600" font-size="18" fill="{color_a}" letter-spacing="2.2">{safe_sub}</text>
</svg>
"""


def _safe_slug(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", name).strip("_").lower()


def _is_safe_svg(raw: bytes) -> bool:
    text = raw.decode("utf-8", errors="ignore").lstrip()
    if not (text.startswith("<svg") or text.startswith("<?xml")):
        return False
    return SVG_DANGEROUS_RE.search(text) is None


def _is_png(raw: bytes) -> bool:
    return raw.startswith(b"\x89PNG\r\n\x1a\n")


def _is_jpeg(raw: bytes) -> bool:
    return raw.startswith(b"\xff\xd8\xff")


def _find_cached_upstream_logo(repo: str) -> Optional[Path]:
    slug = _safe_slug(repo)
    for ext in (".svg", ".png", ".jpg"):
        cand = UPSTREAM_LOGOS_DIR / f"{slug}{ext}"
        if cand.is_file() and cand.stat().st_size > 32:
            return cand
    return None


def sync_upstream_logos() -> Dict[str, Any]:
    """Safely fetches initial upstream GitHub repository logos into assets/logos/upstream/."""
    UPSTREAM_LOGOS_DIR.mkdir(parents=True, exist_ok=True)
    synced: List[Dict[str, str]] = []
    skipped: List[Dict[str, str]] = []

    for script_rel, meta in UPSTREAM_SCRIPT_REPOS.items():
        repo = str(meta["repo"])
        slug = _safe_slug(repo)
        saved_path: Optional[Path] = None
        last_err = "no candidate succeeded"

        for url in meta["candidates"]:
            if not any(str(url).startswith(prefix) for prefix in ALLOWED_UPSTREAM_HOSTS):
                last_err = "blocked non-allowlisted host"
                continue
            req = urllib.request.Request(str(url), headers={"User-Agent": "WireBus-Logo-Inheritor/1.1.0"})
            try:
                with urllib.request.urlopen(req, timeout=12) as resp:
                    raw = resp.read(MAX_UPSTREAM_LOGO_BYTES + 1)
                    if len(raw) > MAX_UPSTREAM_LOGO_BYTES:
                        last_err = "exceeded 512KB limit"
                        continue
                    ext = ""
                    if _is_safe_svg(raw):
                        ext = ".svg"
                    elif _is_png(raw):
                        ext = ".png"
                    elif _is_jpeg(raw):
                        ext = ".jpg"
                    if ext:
                        target = UPSTREAM_LOGOS_DIR / f"{slug}{ext}"
                        target.write_bytes(raw)
                        saved_path = target
                        break
                    last_err = "unrecognized or unsafe image format"
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = str(exc)

        if saved_path is not None:
            synced.append({"script": script_rel, "repo": repo, "logo": str(saved_path.relative_to(REPO_ROOT))})
        else:
            skipped.append({"script": script_rel, "repo": repo, "reason": last_err})

    return {"synced_count": len(synced), "skipped_count": len(skipped), "synced": synced, "skipped": skipped}


def generate_all_logos() -> Dict[str, Any]:
    """Generates all 31 module logos + resolves upstream/custom logos for every script."""
    MOD_LOGOS_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPT_LOGOS_DIR.mkdir(parents=True, exist_ok=True)
    UPSTREAM_LOGOS_DIR.mkdir(parents=True, exist_ok=True)

    registry: Dict[str, Any] = {
        "schema_version": "1.0.0",
        "policy": "Modules use bespoke domain SVGs; scripts inherit their initial upstream repository logo when available and otherwise receive a custom functional SVG.",
        "modules": {},
        "scripts": {},
    }

    # 1. Generate bespoke logo for every module directory (01-31)
    for mod_dir in sorted(p for p in MODULES_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")):
        mod_id = mod_dir.name
        prefix = mod_id.split("-", 1)[0]
        label, emblem, c_a, c_b, sub = MODULE_VISUALS.get(
            mod_id,
            (mod_id.upper()[:12], "cli", "#38BDF8", "#4CE293", "ENERGY MODULE"),
        )
        svg = render_svg_logo(f"MOD {prefix}", label, sub, emblem, c_a, c_b)
        mod_logo = mod_dir / "logo.svg"
        mirror_logo = MOD_LOGOS_DIR / f"{mod_id}.svg"
        mod_logo.write_text(svg, encoding="utf-8")
        mirror_logo.write_text(svg, encoding="utf-8")

        registry["modules"][mod_id] = {
            "id": mod_id,
            "source": "module_custom",
            "logo_path": str(mod_logo.relative_to(REPO_ROOT)),
            "mirror_path": str(mirror_logo.relative_to(REPO_ROOT)),
            "emblem": emblem,
            "title": label,
            "subtitle": sub,
        }

    # 2. Discover every runnable Python script in examples/, vendor-drivers/, scripts/
    all_scripts: List[Path] = []
    for folder in (EXAMPLES_DIR, DRIVERS_DIR, SCRIPTS_DIR):
        if folder.is_dir():
            for py in sorted(folder.iterdir()):
                if py.is_file() and py.suffix == ".py" and not py.name.startswith("_"):
                    all_scripts.append(py)

    for script_path in all_scripts:
        rel = str(script_path.relative_to(REPO_ROOT))
        stem = script_path.stem
        category = script_path.parent.name

        if rel in UPSTREAM_SCRIPT_REPOS:
            up_meta = UPSTREAM_SCRIPT_REPOS[rel]
            repo = str(up_meta["repo"])
            cached = _find_cached_upstream_logo(repo)
            label, emblem, c_a, c_b, sub = up_meta["fallback"]
            fallback_svg_path = SCRIPT_LOGOS_DIR / f"{stem}.svg"
            fallback_svg_path.write_text(
                render_svg_logo("SCRIPT", label, sub, emblem, c_a, c_b),
                encoding="utf-8",
            )
            if cached is not None:
                registry["scripts"][rel] = {
                    "script": rel,
                    "category": category,
                    "source": "inherited_upstream",
                    "upstream_repo": repo,
                    "upstream_url": f"https://github.com/{repo}",
                    "logo_path": str(cached.relative_to(REPO_ROOT)),
                    "fallback_logo_path": str(fallback_svg_path.relative_to(REPO_ROOT)),
                }
            else:
                registry["scripts"][rel] = {
                    "script": rel,
                    "category": category,
                    "source": "custom_functional_fallback",
                    "upstream_repo": repo,
                    "upstream_url": f"https://github.com/{repo}",
                    "logo_path": str(fallback_svg_path.relative_to(REPO_ROOT)),
                }
        else:
            label, emblem, c_a, c_b, sub = CUSTOM_SCRIPT_VISUALS.get(
                rel,
                (stem.replace("_", " ").upper()[:12], "cli", "#38BDF8", "#4CE293", category.upper()),
            )
            badge = "DRIVER" if category == "vendor-drivers" else "CORE"
            custom_svg_path = SCRIPT_LOGOS_DIR / f"{stem}.svg"
            custom_svg_path.write_text(
                render_svg_logo(badge, label, sub, emblem, c_a, c_b),
                encoding="utf-8",
            )
            registry["scripts"][rel] = {
                "script": rel,
                "category": category,
                "source": "custom_functional",
                "logo_path": str(custom_svg_path.relative_to(REPO_ROOT)),
                "emblem": emblem,
                "title": label,
                "subtitle": sub,
            }

    REGISTRY_PATH.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    return registry


def resolve_logo(target: str) -> Optional[Dict[str, Any]]:
    """Resolves logo metadata for any module ID, prefix, or script path/name."""
    if not REGISTRY_PATH.is_file():
        generate_all_logos()
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    t = target.strip()
    if t in reg["modules"]:
        return dict(reg["modules"][t])
    for mid, info in reg["modules"].items():
        if mid.split("-", 1)[0] == t or t in mid:
            return dict(info)
    if t in reg["scripts"]:
        return dict(reg["scripts"][t])
    for sp, info in reg["scripts"].items():
        if Path(sp).stem == t or t in sp:
            return dict(info)
    return None


def audit_logos() -> Tuple[bool, Dict[str, Any]]:
    """Audits that every module (31) and every script has a valid local logo file."""
    if not REGISTRY_PATH.is_file():
        return False, {"error": "Missing assets/logos/logo_registry.json"}
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    missing: List[str] = []

    for mid, info in reg["modules"].items():
        p = REPO_ROOT / info["logo_path"]
        if not p.is_file() or p.stat().st_size < 100:
            missing.append(mid)

    inherited = 0
    custom = 0
    for sp, info in reg["scripts"].items():
        p = REPO_ROOT / info["logo_path"]
        if not p.is_file() or p.stat().st_size < 100:
            missing.append(sp)
        if info.get("source") == "inherited_upstream":
            inherited += 1
        else:
            custom += 1

    summary = {
        "modules_total": len(reg["modules"]),
        "scripts_total": len(reg["scripts"]),
        "scripts_inherited_upstream": inherited,
        "scripts_custom_functional": custom,
        "missing": missing,
    }
    return len(missing) == 0, summary


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="WireBus Module & Script Logo Engine")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate", help="Generate all module SVGs, custom script SVGs, and rebuild registry")
    sub.add_parser("sync-upstream", help="Fetch initial upstream repo logos from GitHub and rebuild registry")
    p_res = sub.add_parser("resolve", help="Resolve logo metadata for any module or script")
    p_res.add_argument("target", help="Module ID/prefix or script name/path")
    p_res.add_argument("--json", action="store_true")
    sub.add_parser("audit", help="Audit 100% logo coverage across all modules and scripts")

    args = parser.parse_args(argv)
    if args.command == "sync-upstream":
        sync_res = sync_upstream_logos()
        generate_all_logos()
        print(json.dumps(sync_res, indent=2))
        return 0

    if args.command == "generate":
        reg = generate_all_logos()
        ok, summary = audit_logos()
        print(f"🎨 [WireBus Logos] Generated {summary['modules_total']} module logos & indexed {summary['scripts_total']} scripts "
              f"(inherited={summary['scripts_inherited_upstream']}, custom={summary['scripts_custom_functional']})")
        return 0 if ok else 1

    if args.command == "resolve":
        found = resolve_logo(args.target)
        if not found:
            print(f"❌ No logo found for '{args.target}'", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(found, indent=2))
        else:
            print(f"🎨 {args.target} -> {found['logo_path']} (source={found['source']})")
        return 0

    if args.command == "audit":
        ok, summary = audit_logos()
        print(json.dumps(summary, indent=2))
        return 0 if ok else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
