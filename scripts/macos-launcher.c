#include <errno.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    char executable[PATH_MAX];
    char resolved[PATH_MAX];
    char python[PATH_MAX];
    uint32_t size = sizeof(executable);

    if (_NSGetExecutablePath(executable, &size) != 0 ||
        realpath(executable, resolved) == NULL) {
        fputs("Unable to resolve the OES Toolbox launcher path.\n", stderr);
        return 1;
    }

    char *filename = strrchr(resolved, '/');
    if (filename == NULL) {
        return 1;
    }
    *filename = '\0';

    int length = snprintf(python, sizeof(python), "%s/../Resources/runtime/bin/python3", resolved);
    if (length < 0 || (size_t)length >= sizeof(python)) {
        return 1;
    }

    char **arguments = calloc((size_t)argc + 4, sizeof(*arguments));
    if (arguments == NULL) {
        return 1;
    }
    arguments[0] = python;
    arguments[1] = "-I";
    arguments[2] = "-m";
    arguments[3] = "OES_toolbox";
    for (int index = 1; index < argc; ++index) {
        arguments[index + 3] = argv[index];
    }
    execv(python, arguments);
    fprintf(stderr, "Unable to start the OES Toolbox runtime: %s\n", strerror(errno));
    return 1;
}
