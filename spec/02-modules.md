# 2 · Modules

Each rule pairs a program that should be rejected with a working alternative.
Most rules here need several files, so they link a test that builds both programs.
Run the examples with `ev verify spec --chapter 2`. A failing rule records a
difference between the contract and the compiler.

### modules.folder

A module is a folder. Its name is the path of the folder, with a `.` for every `/`: the files in `shapes/round/` start with `module shapes.round`.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350Folder

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350FolderRefused

Tests: accept m46FilesystemModules/m46_filesystem_modules_test.ev:TestM46DirectoryOwnedModule

Tests: reject m46FilesystemModules/m46_filesystem_modules_test.ev:TestM46RejectsMixedRootBeforePublication

Why: The name shows where the code is.

Fix: Correct the `module` line, or move the file.

### modules.start-folder

The names are checked the same way whatever folder `ev` is started in.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350StartFolderSame

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350StartFolder

Why: A program that builds in one place must build in the other.

Fix: Correct the `module` line, or move the file.

### modules.file-name

The name of a file has no meaning. A file next to `main.ev` isn't a module of its own.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350FileName

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350FileNameRefused

Why: Only folders name modules.

Fix: Put the file in a folder with the name of the module.

### modules.several-files

All files in a folder form one module. They share every name, also the private ones, and declare each name once.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350SeveralFiles

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350SeveralFilesRefused

Why: A module has one set of names.

Fix: Remove or rename one of the two.

### modules.unique-name

Functions and types share their names, so a module can't have a function and a type of the same name.

```ev reject EV102 line=5
module main

fn Size() -> i32 { return 4 }

type Size struct { X i32 }

fn main() -> i32 {
    return 0
}
```

Why: `Size` could mean either.

Fix: Rename one.

```ev run 4
module main

fn size() -> i32 { return 4 }

type Size struct { X i32 }

fn main() -> i32 {
    return Size{X: size()}.X
}
```

### modules.no-cycle

Modules can't import each other in a circle, and a module can't import itself.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350NoCycle

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350NoCycleRefused

Why: Each module can then be read and checked without the ones that use it.

Fix: Move what both need into a third module.

### modules.main

`main` can import modules, but no module can import `main`. [start.main](14-running-a-program.md#startmain) describes the function that a program starts with.

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350ImportMainRefused

Why: It would be a circle.

Fix: Move the function into the module, or into another one.

```ev run 4
module main

use std.text

fn main() -> i32 {
    return i32(text.ByteLen("abcd"))
}
```

### modules.root

The source folder of a package holds one module: `main`, or a module with the name of the package.

Tests: accept m61LibraryPackages/m61_library_packages_test.ev:TestM61Case6101RootModuleIsTheLibrary

Tests: reject m61LibraryPackages/m61_library_packages_test.ev:TestM61Case6102OneModuleInTheSourceRoot

Why: A package is a program or a library.

Fix: Move the files of one of them into a folder.

### modules.library

A package without `main` is a library. Building it checks all of its modules and writes no program.

Tests: accept m61LibraryPackages/m61_library_packages_test.ev:TestM61Case6105BuildingALibraryChecksIt

Nothing to reject: A library is complete without `main`.

### modules.hyphen

In a package, a `-` in the name of a folder becomes `_` in the name of the module.

Tests: accept m59Dependencies/m59_dependencies_test.ev:TestM59Case5907HyphenatedFolders

Tests: reject m61LibraryPackages/m61_library_packages_test.ev:TestM61Case6103RootModuleHasOneFolder

Why: `html-views` and `html_views` are the same module, and a module has one folder.

Fix: Keep one of the two folders.

### imports.use

`use` makes a module available. It names a module of the standard library, which starts with `std.`, or of this program.

```ev reject EV104 line=3
module main

use std.missing

fn main() -> i32 {
    return 0
}
```

```ev reject EV104 line=3
module main

use missing

fn main() -> i32 {
    return 0
}
```

Why: There is no such module.

Fix: Correct the name.

```ev run 4
module main

use std.text

fn main() -> i32 {
    return i32(text.ByteLen("abcd"))
}
```

### imports.last-name

The last part of its name stands for the module. The full name works too.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    cli.Out("a")
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    std.cli.Out("a")
    return 0
}
```

```ev reject EV102 line=6
module main

use std.cli

fn main() -> i32 {
    my.cli.Out("a")
    return 0
}
```

Why: Only an imported module has a name in the file, and it must be written exactly.

Fix: Add the `use` line.

```ev run ab4
module main

use std.cli

fn main() -> i32 {
    cli.Out("a")
    std.cli.Out("b")
    return 4
}
```

### imports.as

`use module as name` gives the module another name in this file. Its own name then doesn't work.

```ev reject EV102 line=6
module main

use std.cli as out

fn main() -> i32 {
    cli.Out("a")
    return 0
}
```

```ev reject EV102 line=6
module main

use std.cli as out

fn main() -> i32 {
    std.cli.Out("a")
    return 0
}
```

Why: A module has one name in a file.

Fix: Use the new name everywhere.

```ev run a4
module main

use std.cli as out

fn main() -> i32 {
    out.Out("a")
    return 4
}
```

### imports.once

A file imports a module once.

```ev reject EV103 line=4
module main

use std.cli
use std.cli

fn main() -> i32 {
    return 0
}
```

Why: The second line changes nothing.

Fix: Remove it.

```ev run a4
module main

use std.cli
use std.text

fn main() -> i32 {
    cli.Out("a")
    return i32(text.ByteLen("abcd"))
}
```

### imports.same-last-name

Two modules with the same last name can't both use it in one file.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350SameLastName

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350SameLastNameRefused

Why: The name could mean either.

Fix: Give one of them another name with `as`.

### imports.per-file

An import counts only for its own file. Other files of the module, and files that import the module, don't get it.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350ImportsPerFile

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350ImportsPerFileRefused

Why: Each file shows everything it uses.

Fix: Add the `use` line to every file that needs it.

### imports.from

`from name use module` imports from the package that `ev.json` lists under `name`. Several modules can stand in braces.

Tests: accept m61LibraryPackages/m61_library_packages_test.ev:TestM61Case6113ImportForms

Tests: reject m61LibraryPackages/m61_library_packages_test.ev:TestM61Case6116FromNamesADependency

Tests: reject m61LibraryPackages/m61_library_packages_test.ev:TestM61Case6114OldFormSaysWhatToWrite

Why: `from` takes the name of a package and nothing else.

Fix: Write `from auth use web.tokens`.

### visibility.public

Other modules can use only the names that start with a capital letter. This holds for functions, enums, new types, aliases and constraints.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350Private

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350PrivateRefused

Why: The rest can change without breaking other modules.

Fix: Use a public function, or give the name a capital letter.

### visibility.records

A record type that starts with a small letter is private too.

```ev reject EV102 line=6
module main

use std.http

fn main() -> i32 {
    var config http.transportConfig
    return 0
}
```

Why: It is part of how the module works inside.

Fix: Use a public type, or a function that returns what you need.

```ev run 4
module main

use std.text

fn main() -> i32 {
    var cell text.Cell
    return i32(text.ByteLen("abcd"))
}
```

### visibility.fields

A field whose name starts with a small letter is private: other modules can't read it, set it or name it in a literal. A macro of the module that declares the record can use it, also when another module calls the macro.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350OwnFields

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350PrivateField

Why: A module can then change such a field without breaking the programs that use it.

Fix: Start the name with a capital letter, or add a function or macro to the module that declares the record.

### names.module-call

`module.Name(...)` calls a function of that module.

```ev reject EV102 line=6
module main

use std.cli

fn main() -> i32 {
    cli.Missing("a")
    return 0
}
```

Why: The module has no such function.

Fix: Correct the name.

```ev run a4
module main

use std.cli

fn main() -> i32 {
    cli.Out("a")
    return 4
}
```

### names.own-module

A module can also use its own name before its functions.

```ev reject EV102 line=6
module main

fn four() -> i32 { return 4 }

fn main() -> i32 {
    return main.five()
}
```

Why: It is checked like any other module.

Fix: Correct the name.

```ev run 4
module main

fn four() -> i32 { return 4 }

fn main() -> i32 {
    return main.four()
}
```

### names.short-call

A function or macro of another module always needs the module before it, also when no other function has the name. A call without a module names a function or macro of this module, which wins over an imported one with the same name.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350UnqualifiedCall

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350UnqualifiedCallRefused

Why: A reader can tell from the call which module the function comes from.

Fix: Write the module before the name, as in `left.Side()`. `use left as l` keeps it short.

### names.unknown-call

A call without a module names a function of this module, a variable or a built-in function.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return missing(4)
}
```

Why: Nothing has that name.

Fix: Declare it, or import its module.

```ev run 8
module main

use std.text

fn half(count i32) -> i32 { return count / 2 }

fn main() -> i32 {
    let twice = fn(count i32) -> i32 { return count * 2 }
    return half(twice(i32(text.ByteLen("abcd")) + i32(len("abcd"))))
}
```

### names.type

A type of another module always needs the module before it.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM93Case9350QualifiedType

Tests: reject moduleRules/m93_module_rules_test.ev:TestM93Case9350QualifiedTypeRefused

Why: Only functions can be written without it.

Fix: Write `shapes.Point`.

### names.skipped-code

Names are checked everywhere, also in code that never runs.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if false { return missing() }
    return 4
}
```

```ev reject EV102 line=6
module main

use std.cli

fn main() -> i32 {
    if false { cli.Missing() }
    return 4
}
```

Why: The check doesn't depend on what the program does.

Fix: Correct or remove the call.

```ev run 5
module main

fn four() -> i32 { return 4 }

fn main() -> i32 {
    if false { return four() }
    return 5
}
```

### packages.view

A package says which of its names other packages can use. A public name that isn't on the list is refused.

Tests: accept lockedViews/locked_views_test.ev:TestM14LockedViewPair

Tests: reject lockedViews/locked_views_test.ev:TestM14ProducerInternalDeclarations

Why: The author promises to keep only what is listed.

Fix: Use a listed name, or a view that has it.

### packages.checked

A call into another package is checked like a call in the same program.

Tests: accept lockedViews/locked_views_test.ev:TestM14LockedAliasesAndTransitiveViews

Tests: reject m38LockedCalls/m38_locked_calls_test.ev:TestM38Case3813MissingMemberThroughLockedAlias

Why: The package has no such function.

Fix: Correct the name.

### packages.two-releases

A program can use two releases of one package. `ev.json` lists each under its own name, and each module gets its own name in the file.

Tests: accept criticalSections/m23_critical_test.ev:TestSideBySidePackageReleases

Tests: reject m59Dependencies/m59_dependencies_test.ev:TestM59Case5902TwoReleasesWithLocalNames

Why: The original name could mean either release.

Fix: Import each with `as`, and use those names.
