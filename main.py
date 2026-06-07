import os
import sys
import argparse
import asyncio
import shutil  # 파일 복사(shutil.copy2)를 처리하기 위해 도입된 라이브러리

# Python의 시스템 검색 경로(path)에 'src' 폴더를 수동으로 등록하여,
# 로컬에 있는 sfx, tts, mixer 모듈들을 import할 수 있게 환경을 맞춥니다.
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from sfx import build_all_sfx
from tts import build_all_tts
from mixer import mix_project

async def run_pipeline(voice="ko-KR-InJoonNeural"):
    """
    오디오 리소스 생성 및 병합 프로세스를 총괄하는 메인 오케스트레이션 함수입니다.
    폴더 생성 -> BGM 확인 -> SFX 합성 -> TTS 다운로드 -> 최종 믹싱의 5단계 파이프라인을 실행합니다.
    """
    print("=" * 60)
    print("      Black-footed Cat Shorts Audio Production Pipeline      ")
    print("=" * 60)
    
    # [1단계] 저장 폴더 트리 자동 생성
    base_dir = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.join(base_dir, "assets")
    sfx_dir = os.path.join(assets_dir, "sfx")
    tts_dir = os.path.join(assets_dir, "tts")
    
    # 코드의 견고성을 위해 생성 전 폴더 존재 여부를 체크하고, 없으면 생성합니다.
    os.makedirs(assets_dir, exist_ok=True)
    os.makedirs(sfx_dir, exist_ok=True)
    os.makedirs(tts_dir, exist_ok=True)
    
    # [2단계] 사용자 배경음악 탐색 및 환경 정비
    user_bgm_mp3 = os.path.join(base_dir, "Marimba Misfit.mp3")
    custom_bgm_mp3 = os.path.join(assets_dir, "suno_bgm.mp3")
    custom_bgm_wav = os.path.join(assets_dir, "suno_bgm.wav")
    
    # 루트 폴더에 사용자가 업로드한 'Marimba Misfit.mp3'가 있는지 탐색합니다.
    if os.path.exists(user_bgm_mp3):
        print(f"[BGM] Found user BGM: {user_bgm_mp3}")
        # 웹 플레이어(web/index.html)와 파이썬 믹서가 통일된 경로에서 참조할 수 있도록
        # shutil.copy2를 이용하여 메타데이터 보존과 함께 assets 폴더 내로 복사합니다.
        shutil.copy2(user_bgm_mp3, custom_bgm_mp3)
        active_bgm_path = custom_bgm_mp3
    elif os.path.exists(custom_bgm_mp3):
        print(f"[BGM] Custom BGM MP3 found: {custom_bgm_mp3}")
        active_bgm_path = custom_bgm_mp3
    elif os.path.exists(custom_bgm_wav):
        print(f"[BGM] Custom BGM WAV found: {custom_bgm_wav}")
        active_bgm_path = custom_bgm_wav
    else:
        # BGM이 없는 경우, 합성 BGM 라이브러리를 삭제했으므로 에러 메시지를 출력하고 실행을 명시적으로 취소합니다.
        print("[Error] Custom BGM (Marimba Misfit.mp3) not found in the root folder!")
        print("Please place 'Marimba Misfit.mp3' in the project root folder.")
        sys.exit(1)
        
    # [3단계] 효과음(SFX) 합성 단계 호출
    # sfx.py 내부 함수를 실행해 7가지 효과음을 수학적으로 합성하여 assets/sfx 폴더에 배치합니다.
    print("\n[SFX] Synthesizing 7 mathematical sound effects...")
    build_all_sfx(sfx_dir, fs=24000)
    
    # [4단계] 나레이션(TTS) 수신 및 PCM 변환 단계 호출
    # tts.py 내부 비동기 함수를 구동해 MS 클라우드로부터 한국어 나레이션을 수신합니다.
    print(f"\n[TTS] Generating Korean narration voice clips using voice: {voice}...")
    await build_all_tts(tts_dir, voice=voice)
    
    # [5단계] 모든 오디오 소스의 자동 볼륨 덕킹 기반 최종 병합
    output_mix_path = os.path.join(assets_dir, "final_mix.wav")
    print("\n[MIXER] Mixing components with auto-ducking BGM...")
    mix_project(
        sfx_dir=sfx_dir,
        tts_dir=tts_dir,
        bgm_path=active_bgm_path,
        output_path=output_mix_path,
        duration_seconds=100,
        fs=24000
    )
    
    # 윈도우 파워쉘 인코딩 충돌을 방지하기 위해 이모지를 사용하지 않고 텍스트로만 성공 로그를 표시합니다.
    print("\n" + "=" * 60)
    print("Pipeline Completed Successfully!")
    print(f"Generated BGM:         {active_bgm_path}")
    print(f"Generated final mix:   {output_mix_path}")
    print("=" * 60)
    print("Listen to the results on the visual dashboard by opening:")
    print(f"file:///{os.path.join(base_dir, 'web', 'index.html').replace('\\', '/')}")
    print("=" * 60)

if __name__ == "__main__":
    # 파서 옵션을 통해 커맨드 라인 인자로 나레이션 목소리(ko-KR-InJoonNeural 등)를 동적 제어할 수 있게 돕습니다.
    parser = argparse.ArgumentParser(description="Black-footed Cat Audio Pipeline")
    parser.add_argument(
        "--voice", 
        type=str, 
        default="ko-KR-InJoonNeural", 
        help="Korean voice to use. Female: ko-KR-SunHiNeural, Male: ko-KR-InJoonNeural."
    )
    args = parser.parse_args()
    
    # 비동기로 작성된 edge-tts 다운로더를 안정적으로 구동시키기 위해 asyncio의 이벤트 루프를 열어줍니다.
    asyncio.run(run_pipeline(voice=args.voice))
