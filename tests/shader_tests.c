#include "shader.h"
#include "gl.h"

static int failures;
#define CHECK(condition) do { if(!(condition)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#condition); failures++; } } while(0)

static char *translate(const char *source,unsigned int stage) { SentrixShaderOptions options={stage,NULL,0}; return sentrix_translate_shader(source,strlen(source),&options); }

int main(void) {
    char *s=translate("#version 150 core\nin vec3 Position;\nout vec4 color;\nvoid main(){ gl_Position=vec4(Position,1.0); }",GL_VERTEX_SHADER);
    CHECK(s && strstr(s,"#version 300 es")); CHECK(s && strstr(s,"precision highp float")); CHECK(s && strstr(s,"in vec3 Position")); free(s);
    s=translate("#version 120\nattribute vec3 Position;\nvarying vec2 uv;\nvoid main(){ gl_Position=vec4(Position,1.0); }",GL_VERTEX_SHADER);
    CHECK(s && strstr(s,"in vec3 Position")); CHECK(s && strstr(s,"out vec2 uv")); free(s);
    s=translate("#version 120\nvarying vec2 uv;\nuniform sampler2D tex;\nvoid main(){ gl_FragColor=texture2D(tex,uv); }",GL_FRAGMENT_SHADER);
    CHECK(s && strstr(s,"in vec2 uv")); CHECK(s && strstr(s,"out vec4 sentrix_frag_color")); CHECK(s && strstr(s,"sentrix_frag_color=texture(tex,uv)")); free(s);
    s=translate("#version 150\n// texture2D and gl_FragColor stay in comments\nvoid main(){ /* attribute */ }",GL_VERTEX_SHADER);
    CHECK(s && strstr(s,"// texture2D and gl_FragColor stay in comments")); CHECK(s && strstr(s,"/* attribute */")); free(s);
    s=translate("#version 300 es\nprecision mediump float;\nvoid main(){}",GL_FRAGMENT_SHADER);
    CHECK(s && strstr(s,"#version 300 es")); CHECK(s && strstr(s,"precision mediump float")); CHECK(s && !strstr(s,"precision highp float")); free(s);
    s=translate("\xEF\xBB\xBF#version 150\nvoid main(){}",GL_VERTEX_SHADER);
    CHECK(s && (unsigned char)s[0]=='#'); CHECK(s && strstr(s,"#version 300 es")); free(s);
    s=translate("#version 150\n#extension GL_ARB_explicit_attrib_location : enable\nvoid main(){}",GL_VERTEX_SHADER);
    CHECK(s && !strstr(s,"GL_ARB_explicit_attrib_location")); free(s);
    s=translate("#version 150\nvoid main(){ gl_FragData[1]=vec4(1.0); }",GL_FRAGMENT_SHADER);
    CHECK(s && strstr(s,"layout(location = 1) out vec4 sentrix_frag_data_1")); CHECK(s && strstr(s,"sentrix_frag_data_1=vec4")); free(s);
    { SentrixBinding bindings[]={{"color",2}}; SentrixShaderOptions options={GL_FRAGMENT_SHADER,bindings,1}; s=sentrix_translate_shader("#version 150\nout vec4 color;\nvoid main(){}",strlen("#version 150\nout vec4 color;\nvoid main(){}"),&options); CHECK(s && strstr(s,"layout(location = 2) out vec4 color")); free(s); }
    s=translate("#version 330\n#extension GL_ARB_separate_shader_objects : require\nvoid main(){ int i=gl_VertexIndex; gl_Position=vec4(float(i),1.0f,0.0,1.0); }",GL_VERTEX_SHADER);
    CHECK(s && strstr(s,"#version 300 es")); CHECK(s && strstr(s,"gl_VertexID")); CHECK(s && !strstr(s,"gl_VertexIndex")); CHECK(s && !strstr(s,"1.0f")); CHECK(s && !strstr(s,"GL_ARB_separate_shader_objects")); free(s);
    s=translate("#version 330\nuniform usamplerBuffer TerrainVertexBuffer;\nvoid main(){ uvec4 data=texelFetch(TerrainVertexBuffer,1); }",GL_VERTEX_SHADER);
    CHECK(s && strstr(s,"#version 320 es")); CHECK(s && strstr(s,"#extension GL_EXT_texture_buffer : enable")); CHECK(s && strstr(s,"usamplerBuffer TerrainVertexBuffer")); free(s);
    s=translate("#version 330\nlayout (input_attachment_index = 2) uniform subpassInput Bins0;\nvoid main(){ vec4 color=subpassLoad(Bins0); }",GL_FRAGMENT_SHADER);
    CHECK(s && strstr(s,"uniform sampler2D Bins0")); CHECK(s && strstr(s,"texelFetch(Bins0, ivec2(gl_FragCoord.xy), 0)")); CHECK(s && !strstr(s,"input_attachment_index")); CHECK(s && !strstr(s,"subpassLoad")); free(s);
    s=translate("#version 330\nuniform usamplerBuffer V;\nuniform sampler2D T;\nvoid main(){}",GL_VERTEX_SHADER);
    CHECK(s && strstr(s,"precision highp usamplerBuffer;")); CHECK(s && strstr(s,"precision highp sampler2D;")); CHECK(s && !strstr(s,"precision highp samplerBuffer;")); free(s);
    CHECK(sentrix_translate_shader(NULL,0,NULL)==NULL);
    CHECK(sentrix_translate_shader("x",262145,NULL)==NULL);
    return failures?1:0;
}
