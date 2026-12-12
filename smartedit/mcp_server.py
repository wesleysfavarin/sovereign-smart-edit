"""Local MCP adapter using the official v1 SDK (stdio)."""
from mcp.server.fastmcp import FastMCP
from . import core
mcp=FastMCP('SOVEREIGN Smart Edit')
@mcp.tool()
def doctor() -> dict:
    """Check local dependencies and workspace."""
    return core.doctor()
@mcp.tool()
def inspect_video(source:str) -> dict:
    """Inspect a file inside the selected workspace."""
    return core.inspect(source)
@mcp.tool()
def plan_cuts(source:str, subtitle:str|None=None, threshold_db:float=-38, min_silence:float=.8, padding:float=.18) -> dict:
    """Suggest silence cuts and review transcript candidates; no edits are applied."""
    return core.plan(source,subtitle,threshold_db,min_silence,padding)
@mcp.tool()
def review_speech(subtitle:str) -> list[dict]:
    """Flag possible filler, repetition and retakes from SRT; require contextual review."""
    return core.speech_review(subtitle)
@mcp.tool()
def transcribe_local(source:str,output:str,model_dir:str,language:str='pt') -> dict:
    """Write SRT using an already downloaded local faster-whisper model."""
    return core.transcribe(source,output,model_dir,language)
@mcp.tool()
def render_video(source:str,output:str,keep:list[list[float]]|None=None,aspect:str='16:9',resolution:int=720,title:str='',github:str='',github_at:float=30.,outro:str|None=None,denoise:bool=False,normalize:bool=True,subtitle:str|None=None) -> dict:
    """Render approved kept intervals, overlays, audio and optional user-owned outro to a new MP4; never overwrite."""
    return core.render(source,output,keep,aspect,resolution,title,github,github_at,outro,denoise,normalize,subtitle)
@mcp.tool()
def remap_subtitles(subtitle:str,output:str,keep:list[list[float]]) -> dict:
    """Write retimed SRT for approved original-time kept intervals."""
    return core.write_subtitles(subtitle,output,keep)
def main(): mcp.run(transport='stdio')
if __name__=='__main__': main()
