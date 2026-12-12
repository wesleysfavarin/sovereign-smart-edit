"""Local MCP adapter using the official v1 SDK (stdio)."""
from mcp.server.fastmcp import FastMCP
from . import core, integrations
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
@mcp.tool()
def integration_status() -> dict:
    """Report local availability and pinned commits for the four verified offline upstreams."""
    return integrations.status()
@mcp.tool()
def integration_capabilities() -> dict:
    """Map the eight skills to local tools and verified external providers."""
    return integrations.capabilities()
@mcp.tool()
def probe_integration(provider:str,timeout:float=15.) -> dict:
    """Probe a configured local MCP stdio server (makemyclip or weftcut) and list its tools."""
    return integrations.probe_integration(provider,timeout)
@mcp.tool()
def autocut_plan(source:str,transcript:str,preset:str='talk',language:str='en',protect:list[list[float]]|None=None) -> dict:
    """Build an autocut --dry-run plan from a local word-timings JSON; never renders or calls an LLM."""
    return integrations.autocut_plan(source,transcript,preset,language,protect)
@mcp.tool()
def silencecutter_plan(source:str,output:str,preset:str='balanced',threshold:str='auto',min_silence:float=.6,min_speech:float=.25,pad_before:float=.15,pad_after:float=.25,wide_gamut:bool=False) -> dict:
    """Write a new FCPXML with local cutcli; never opens Final Cut or downloads a model."""
    return integrations.silencecutter_plan(source,output,preset,threshold,min_silence,min_speech,pad_before,pad_after,wide_gamut)
def main(): mcp.run(transport='stdio')
if __name__=='__main__': main()
