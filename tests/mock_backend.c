#include "gl.h"
#include "egl.h"

#define MAX_BUFFERS 128
#define MAX_SHADERS 64
struct Buffer { unsigned char *data; size_t size; };
struct Shader { GLenum stage; char *source; };
static struct Buffer buffers[MAX_BUFFERS];
static struct Shader shaders[MAX_SHADERS];
static GLuint next_buffer=1, next_shader=1, next_program=1;
static GLuint bound_element, bound_array, bound_copy_write;
static GLuint draw_calls, map_calls, gen_calls, del_calls, last_count, last_type, last_bound;
static GLuint last_indices[256];
static EGLint max_minor=2, last_minor=-1, last_major=0, last_interval=-1, choose_calls=0, require_es3=0;
static EGLContext current_context;
static int native_base;
static float attrib[4];
static unsigned int attrib_index;

void mock_reset(void) { size_t i; for(i=0;i<MAX_BUFFERS;i++) { free(buffers[i].data); buffers[i].data=NULL; buffers[i].size=0; } for(i=0;i<MAX_SHADERS;i++) { free(shaders[i].source); shaders[i].source=NULL; } next_buffer=1; next_shader=1; next_program=1; bound_element=bound_array=bound_copy_write=0; draw_calls=map_calls=gen_calls=del_calls=last_count=last_type=last_bound=0; memset(last_indices,0,sizeof(last_indices)); max_minor=2; last_minor=-1; last_major=0; last_interval=-1; choose_calls=0; require_es3=0; current_context=NULL; native_base=0; }
void mock_set_max_minor(int value) { max_minor=value; }
void mock_set_require_es3(int value) { require_es3=value; }
void mock_set_native_base(int value) { native_base=value; }
int mock_get_last_minor(void) { return last_minor; }
int mock_get_last_major(void) { return last_major; }
int mock_get_last_interval(void) { return last_interval; }
int mock_get_choose_calls(void) { return choose_calls; }
int mock_get_draw_calls(void) { return (int)draw_calls; }
int mock_get_map_calls(void) { return (int)map_calls; }
int mock_get_gen_calls(void) { return (int)gen_calls; }
int mock_get_del_calls(void) { return (int)del_calls; }
unsigned int mock_get_bound(void) { return bound_element; }
unsigned int mock_get_last_count(void) { return last_count; }
unsigned int mock_get_last_type(void) { return last_type; }
unsigned int mock_get_index(unsigned int index) { return index<256?last_indices[index]:0; }
const char *mock_get_shader_source(unsigned int shader) { return shader<MAX_SHADERS?shaders[shader].source:NULL; }
float mock_get_attrib(unsigned int index) { return index<4?attrib[index]:0; }
unsigned int mock_get_attrib_index(void) { return attrib_index; }

EGLDisplay eglGetDisplay(EGLNativeDisplayType display) { (void)display; return (EGLDisplay)(uintptr_t)1; }
EGLBoolean eglInitialize(EGLDisplay display,EGLint *major,EGLint *minor) { (void)display; if(major) *major=1; if(minor) *minor=5; return EGL_TRUE; }
EGLBoolean eglTerminate(EGLDisplay display) { (void)display; return EGL_TRUE; }
EGLBoolean eglChooseConfig(EGLDisplay display,const EGLint *attribs,EGLConfig *configs,EGLint size,EGLint *count) { size_t i; int es3=0; (void)display; choose_calls++; if(attribs) for(i=0;i<63 && attribs[i]!=EGL_NONE;i+=2) if(attribs[i]==EGL_RENDERABLE_TYPE && (attribs[i+1]&EGL_OPENGL_ES3_BIT)) es3=1; if(require_es3 && !es3) { if(count) *count=0; return EGL_TRUE; } if(configs && size>0) configs[0]=(EGLConfig)(uintptr_t)2; if(count) *count=1; return EGL_TRUE; }
EGLContext eglCreateContext(EGLDisplay display,EGLConfig config,EGLContext share,const EGLint *attribs) { size_t i; (void)display;(void)config;(void)share; last_minor=-1; last_major=0; if(attribs) for(i=0;i<63 && attribs[i]!=EGL_NONE;i+=2) { if(attribs[i]==EGL_CONTEXT_CLIENT_VERSION) last_major=attribs[i+1]; if(attribs[i]==EGL_CONTEXT_MINOR_VERSION) last_minor=attribs[i+1]; } if(last_minor>max_minor) return EGL_NO_CONTEXT; return (EGLContext)(uintptr_t)3; }
EGLBoolean eglMakeCurrent(EGLDisplay display,EGLSurface draw,EGLSurface read,EGLContext context) { (void)display;(void)draw;(void)read; current_context=context; return EGL_TRUE; }
EGLContext eglGetCurrentContext(void) { return current_context; }
EGLBoolean eglSwapInterval(EGLDisplay display,EGLint interval) { (void)display; last_interval=interval; return EGL_TRUE; }
EGLBoolean eglSwapBuffers(EGLDisplay display,EGLSurface surface) { (void)display;(void)surface; return EGL_TRUE; }
EGLint eglGetError(void) { return EGL_SUCCESS; }

static void mock_native_draw(GLenum mode,GLsizei count,GLenum type,const void *indices,GLint base) { (void)mode;(void)indices; draw_calls++; last_count=(GLuint)count; last_type=type; if(count>0) last_indices[0]=(GLuint)base; }
__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *name) { if(strcmp(name,"eglGetProcAddress")==0) return (__eglMustCastToProperFunctionPointerType)eglGetProcAddress; if(strcmp(name,"glDrawElementsBaseVertex")==0 && native_base) return (__eglMustCastToProperFunctionPointerType)mock_native_draw; return NULL; }

void glGetIntegerv(GLenum name,GLint *data) { if(!data) return; switch(name) { case GL_ELEMENT_ARRAY_BUFFER_BINDING:*data=(GLint)bound_element;break; case GL_ARRAY_BUFFER_BINDING:*data=(GLint)bound_array;break; case GL_COPY_WRITE_BUFFER_BINDING:*data=(GLint)bound_copy_write;break; case GL_MAX_TEXTURE_SIZE:*data=4096;break; case GL_MAX_VERTEX_ATTRIBS:*data=16;break; case GL_MAX_TEXTURE_IMAGE_UNITS:*data=8;break; case GL_MAX_VARYING_VECTORS:*data=8;break; case GL_VIEWPORT: data[0]=0;data[1]=0;data[2]=800;data[3]=600;break; case GL_SCISSOR_BOX: data[0]=0;data[1]=0;data[2]=800;data[3]=600;break; default:*data=0;break; } }
void glGetFloatv(GLenum name,GLfloat *data) { if(!data) return; if(name==GL_VIEWPORT || name==GL_SCISSOR_BOX) { data[0]=0;data[1]=0;data[2]=800;data[3]=600; } else if(name==GL_DEPTH_RANGE) { data[0]=0;data[1]=1; } else { data[0]=1;data[1]=1; } }
const GLubyte *glGetString(GLenum name) { (void)name; return (const GLubyte *)"OpenGL ES 3.0 Mock"; }
GLenum glGetError(void) { return GL_NO_ERROR; }
void glGenBuffers(GLsizei n,GLuint *ids) { GLsizei i; for(i=0;i<n;i++) ids[i]=next_buffer++; gen_calls+=(GLuint)n; }
void glDeleteBuffers(GLsizei n,const GLuint *ids) { GLsizei i; for(i=0;i<n;i++) if(ids[i]<MAX_BUFFERS) { free(buffers[ids[i]].data); buffers[ids[i]].data=NULL; buffers[ids[i]].size=0; } del_calls+=(GLuint)n; }
void glBindBuffer(GLenum target,GLuint id) { if(target==GL_ELEMENT_ARRAY_BUFFER) bound_element=id; else if(target==GL_ARRAY_BUFFER) bound_array=id; else if(target==GL_COPY_WRITE_BUFFER) bound_copy_write=id; }
void glBufferData(GLenum target,GLsizeiptr size,const void *data,GLenum usage) { GLuint id=target==GL_ELEMENT_ARRAY_BUFFER?bound_element:target==GL_ARRAY_BUFFER?bound_array:bound_copy_write; (void)usage; if(!id || id>=MAX_BUFFERS || size<0) return; free(buffers[id].data); buffers[id].data=(unsigned char *)malloc((size_t)size); buffers[id].size=(size_t)size; if(data && buffers[id].data) memcpy(buffers[id].data,data,(size_t)size); }
void glBufferSubData(GLenum target,GLintptr offset,GLsizeiptr size,const void *data) { GLuint id=target==GL_ELEMENT_ARRAY_BUFFER?bound_element:target==GL_ARRAY_BUFFER?bound_array:bound_copy_write; if(!id || id>=MAX_BUFFERS || offset<0 || size<0 || (size_t)offset+(size_t)size>buffers[id].size) return; if(data) memcpy(buffers[id].data+offset,data,(size_t)size); }
void glCopyBufferSubData(GLenum read,GLenum write,GLintptr ro,GLintptr wo,GLsizeiptr size) { (void)read;(void)write;(void)ro;(void)wo;(void)size; }
void glGetBufferParameteriv(GLenum target,GLenum pname,GLint *value) { GLuint id=target==GL_ELEMENT_ARRAY_BUFFER?bound_element:target==GL_ARRAY_BUFFER?bound_array:bound_copy_write; if(pname==GL_BUFFER_SIZE) *value=id<MAX_BUFFERS?(GLint)buffers[id].size:0; }
void *glMapBufferRange(GLenum target,GLintptr offset,GLsizeiptr size,GLbitfield access) { GLuint id=target==GL_ELEMENT_ARRAY_BUFFER?bound_element:target==GL_ARRAY_BUFFER?bound_array:bound_copy_write; (void)access; map_calls++; if(!id || id>=MAX_BUFFERS || offset<0 || size<0 || (size_t)offset+(size_t)size>buffers[id].size) return NULL; return buffers[id].data+offset; }
GLboolean glUnmapBuffer(GLenum target) { (void)target; return GL_TRUE; }
static unsigned int index_at(const unsigned char *data,GLenum type) { if(type==GL_UNSIGNED_BYTE) return data[0]; if(type==GL_UNSIGNED_SHORT) return (unsigned int)data[0]|((unsigned int)data[1]<<8); return (unsigned int)data[0]|((unsigned int)data[1]<<8)|((unsigned int)data[2]<<16)|((unsigned int)data[3]<<24); }
void glDrawElements(GLenum mode,GLsizei count,GLenum type,const void *indices) { size_t i,item=type==GL_UNSIGNED_BYTE?1:type==GL_UNSIGNED_SHORT?2:4; const unsigned char *data; (void)mode; draw_calls++; last_count=(GLuint)count; last_type=type; last_bound=bound_element; data=bound_element && bound_element<MAX_BUFFERS?buffers[bound_element].data+(uintptr_t)indices:(const unsigned char *)indices; if(data) for(i=0;i<(size_t)count && i<256;i++) last_indices[i]=index_at(data+i*item,type); }
void glDrawRangeElements(GLenum mode,GLuint start,GLuint end,GLsizei count,GLenum type,const void *indices) { (void)start;(void)end; glDrawElements(mode,count,type,indices); }
void glDrawElementsInstanced(GLenum mode,GLsizei count,GLenum type,const void *indices,GLsizei instances) { (void)instances; glDrawElements(mode,count,type,indices); }
GLuint glCreateShader(GLenum stage) { GLuint id=next_shader++; if(id<MAX_SHADERS) shaders[id].stage=stage; return id; }
void glDeleteShader(GLuint shader) { if(shader<MAX_SHADERS) { free(shaders[shader].source); shaders[shader].source=NULL; } }
void glShaderSource(GLuint shader,GLsizei count,const GLchar *const *source,const GLint *lengths) { size_t total=0,i,n; char *joined; if(shader>=MAX_SHADERS || count<=0 || !source) return; for(i=0;i<(size_t)count;i++) { n=lengths && lengths[i]>=0?(size_t)lengths[i]:strlen(source[i]); total+=n; } joined=(char *)malloc(total+1); total=0; for(i=0;i<(size_t)count;i++) { n=lengths && lengths[i]>=0?(size_t)lengths[i]:strlen(source[i]); memcpy(joined+total,source[i],n); total+=n; } joined[total]='\0'; free(shaders[shader].source); shaders[shader].source=joined; }
void glGetShaderSource(GLuint shader,GLsizei size,GLsizei *length,GLchar *source) { size_t n; if(shader>=MAX_SHADERS || !shaders[shader].source) return; n=strlen(shaders[shader].source); if(size>0 && source) { size_t copy=n>(size_t)size-1?(size_t)size-1:n; memcpy(source,shaders[shader].source,copy); source[copy]='\0'; } if(length) *length=(GLsizei)n; }
void glGetShaderiv(GLuint shader,GLenum pname,GLint *value) { if(pname==GL_SHADER_TYPE && shader<MAX_SHADERS) *value=(GLint)shaders[shader].stage; else if(pname==GL_COMPILE_STATUS) *value=1; else if(value) *value=0; }
void glCompileShader(GLuint shader) { (void)shader; }
void glTexBuffer(GLenum target,GLenum format,GLuint buffer) { (void)target;(void)format;(void)buffer; }
GLuint glCreateProgram(void) { return next_program++; }
void glDeleteProgram(GLuint program) { (void)program; }
void glAttachShader(GLuint program,GLuint shader) { (void)program;(void)shader; }
void glDetachShader(GLuint program,GLuint shader) { (void)program;(void)shader; }
void glLinkProgram(GLuint program) { (void)program; }
void glEnable(GLenum cap) { (void)cap; }
void glDisable(GLenum cap) { (void)cap; }
GLboolean glIsEnabled(GLenum cap) { (void)cap; return GL_FALSE; }
void glClearDepthf(GLfloat depth) { (void)depth; }
void glDepthRangef(GLfloat near_value,GLfloat far_value) { (void)near_value;(void)far_value; }
void glVertexAttrib4f(GLuint index,GLfloat x,GLfloat y,GLfloat z,GLfloat w) { attrib_index=index; attrib[0]=x; attrib[1]=y; attrib[2]=z; attrib[3]=w; }
