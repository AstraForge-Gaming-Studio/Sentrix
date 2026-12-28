#define _POSIX_C_SOURCE 200809L
#include "gl.h"
#include "egl.h"

static int failures;
#define CHECK(condition) do { if(!(condition)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#condition); failures++; } } while(0)
#define SYM(handle,type,name) ((type)dlsym(handle,name))

int main(int argc,char **argv) {
    void *renderer,*mock; typedef int (*int_fn)(void); typedef int (*version_fn)(const char *); typedef const GLubyte *(*string_fn)(GLenum); typedef void (*intv_fn)(GLenum,GLint *); typedef void (*mode_fn)(GLenum); typedef void (*void_fn)(void); typedef void (*translate_fn)(GLfloat,GLfloat,GLfloat); typedef void (*double_fn)(GLenum,GLdouble *); typedef EGLBoolean (*current_fn)(EGLDisplay,EGLSurface,EGLSurface,EGLContext); typedef __eglMustCastToProperFunctionPointerType (*proc_fn)(const char *); GLdouble matrix[16]; GLint value=0; EGLContext context=(EGLContext)(uintptr_t)3;
    if(argc!=3) return 2;
    setenv("SENTRIX_EGL",argv[2],1); setenv("SENTRIX_GLES",argv[2],1); setenv("SENTRIX_LEGACY","1",1); setenv("LIBGL_NOBANNER","1",1);
    renderer=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL); CHECK(renderer); if(!renderer) { fprintf(stderr,"%s\n",dlerror()); return 1; }
    mock=dlopen(argv[2],RTLD_NOW|RTLD_LOCAL); CHECK(mock); if(!mock) return 1;
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("rd-132211")==1);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("c0.0.11a")==1);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("b1.8.1")==1);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("1.12.2")==1);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("1.16.5")==1);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("20w44a")==1);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("20w45a")==0);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("1.17-pre1")==0);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("1.17.1")==0);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("1.21.11")==0);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("26.4.1")==0);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("latest")==0);
    CHECK(SYM(renderer,version_fn,"sentrix_mc_version_is_legacy")("not-a-version")==-1);
    CHECK(SYM(renderer,int_fn,"sentrix_legacy_mode")()==1);
    CHECK(SYM(renderer,int_fn,"sentrix_legacy_available")()==1);
    CHECK(strstr((const char *)SYM(renderer,string_fn,"glGetString")(GL_VERSION),"2.1 Sentrix")!=NULL);
    SYM(renderer,intv_fn,"glGetIntegerv")(GL_MAJOR_VERSION,&value); CHECK(value==2);
    SYM(renderer,intv_fn,"glGetIntegerv")(GL_MINOR_VERSION,&value); CHECK(value==1);
    CHECK(SYM(renderer,current_fn,"eglMakeCurrent")((EGLDisplay)(uintptr_t)1,EGL_NO_SURFACE,EGL_NO_SURFACE,context)==EGL_TRUE);
    CHECK(SYM(renderer,proc_fn,"eglGetProcAddress")("glBegin")!=NULL);
    CHECK(SYM(renderer,proc_fn,"eglGetProcAddress")("glVertex3f")!=NULL);
    SYM(renderer,mode_fn,"glMatrixMode")(GL_MODELVIEW);
    SYM(renderer,void_fn,"glLoadIdentity")();
    SYM(renderer,translate_fn,"glTranslatef")(2.0f,3.0f,4.0f);
    SYM(renderer,double_fn,"glGetDoublev")(GL_MODELVIEW_MATRIX,matrix);
    CHECK(matrix[12]==2.0 && matrix[13]==3.0 && matrix[14]==4.0);
    dlclose(mock); dlclose(renderer); return failures?1:0;
}
