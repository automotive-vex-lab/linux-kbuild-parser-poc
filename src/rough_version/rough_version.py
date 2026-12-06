class DevVer:
    __d = dict(
            a = -4, alpha = -4,
            b = -3, beta = -3,
            g = -2, m = -2, gamma = -2,
            rc = -1,
            ga = 0, stable = 0, release = 0,
    )

    __post = dict (
            p = 0.1, patch = 0.1,
    )

    @classmethod
    def is_devver(cls, text, is_last_chunk: bool=False) -> bool:
        if is_last_chunk and len(text) == 1 and text.lower() in cls.__d:
            return False

        return text.lower() in cls.__d

    @classmethod
    def is_postrelease(cls, text):
        return text.lower() in cls.__post

    @classmethod
    def from_text(cls, text):
        return cls.__d[text.lower()]

_wildcard = '*'
_is_wildcard = lambda c: c == _wildcard
_is_delimiter = lambda c: (not _is_wildcard(c) and not c.isalnum())
_value_type = 'value'
_text_type = 'text'
_wildcard_type = 'wildcard'

class VersionChunk:
    def __init__(self, ver='', is_last_chunk: bool=False):
        self.__text = str(ver)

        if not ver:
            self.__value = 0
            self.__type = _value_type
        elif ver.isdecimal():
            self.__value = int(ver)
            self.__type = _value_type
        elif DevVer.is_devver(self.text, is_last_chunk):
            self.__value = DevVer.from_text(self.text)
            self.__type = _value_type
        elif _is_wildcard(self.text):
            self.__value = _wildcard
            self.__type = _wildcard_type
        else:
            self.__value = self.text
            self.__type = _text_type

    @property
    def text(self):
        return self.__text

    @property
    def value(self):
        return self.__value

    @property
    def type(self):
        return self.__type

    def __repr__(self):
        return self.__text

    def __str__(self):
        return self.__text

    def __eq__(self, other):
        if self.__type == other.__type:
            return self.__value == other.__value
        elif _wildcard_type in (self.__type, other.__type):
            return True
        else:
            return self.__text == other.__text

    def __ne__(self, other):
        return not self.__eq__(other)

    def __lt__(self, other):
        if self.__type == other.__type:
            return self.__value < other.__value
        elif _wildcard_type in (self.__type, other.__type):
            return True
        else:
            return self.__text < other.__text

    def __le__(self, other):
        if self.__type == other.__type:
            return self.__value <= other.__value
        elif _wildcard_type in (self.__type, other.__type):
            return True
        else:
            return self.__text <= other.__text

    def __gt__(self, other):
        if self.__type == other.__type:
            return self.__value > other.__value
        elif _wildcard_type in (self.__type, other.__type):
            return True
        else:
            return self.__text > other.__text

    def __ge__(self, other):
        if self.__type == other.__type:
            return self.__value >= other.__value
        elif _wildcard_type in (self.__type, other.__type):
            return True
        else:
            return self.__text >= other.__text

def _count(text, func):
    l = 0
    for c in text:
        if not func(c):
            break
        l += 1

    return l

def _next_chunk(ver_text):
    chunk = ''
    prev_type = None
    type_of = lambda c: _value_type if c.isdecimal() else _wildcard_type if _is_wildcard(c) else _text_type

    for c in ver_text:
        if _is_delimiter(c):
            break

        if not chunk:
            prev_type = type_of(c)
        elif prev_type != type_of(c):
            break

        chunk += c

    chunk_len = len(chunk)
    if DevVer.is_postrelease(chunk):
        '''
        Postrelease case, for example '1.0p1', '1.0.patch1'
        '''
        pn = _count(ver_text[chunk_len:], lambda c: c.isdecimal())
        if pn:
            chunk = ver_text[chunk_len:chunk_len + pn]
            chunk_len += pn

    delimiter_len = _count(ver_text[chunk_len:], _is_delimiter)

    if not chunk:
        '''
        Irregular case, for example starts with delimiter text.
        '''
        return _next_chunk(ver_text[delimiter_len:])

    rest = ver_text[chunk_len + delimiter_len:]
    chunk = VersionChunk(chunk, is_last_chunk=not rest)
    return chunk, rest

def _is_hash(text):
    return text.isalnum() and 32 <= len(text)

def _is_decimal_in(text):
    for c in text:
        if c.isdecimal():
            return True
    return False

def _iter_version_text(ver_text):
    if _is_hash(ver_text):
        # Maybe hash sum like md5, sha1, etc.
        yield VersionChunk(ver_text)
    elif not _is_decimal_in(ver_text):
        # A very unique version
        yield VersionChunk(ver_text)
    else:
        # Skip non decimal charactors
        i = 0
        for i, c in enumerate(ver_text):
            if c.isdecimal() or _is_wildcard(c):
                ver_text = ver_text[i:]
                break

        rest = ver_text
        while rest:
            chunk, rest = _next_chunk(rest)
            yield chunk

class RoughVersion:
    _ignored_pattern = [
        r'\.el[0-9]+$',   # Workaround for RHEL release version
        r'\+git[0-9a-zA-Z]*$', # Workaround for patched version suffix, e.x. 10.53.2+git7221585079
    ]

    def __init__(
        self, text: str = '',
        ignore_prefix: str = '',
        ignore_suffix: str = '',
    ):
        text = str(text)
        self.__text = text
        self.__ignore_prefix = ignore_prefix
        self.__ignore_suffix = ignore_suffix
        self.epoch = ''

        # Epoch version pattern (e.g. 1:2.1-p1, 1:xxx.xxx.xxx)
        if ':' in text:
            sep = text.find(':')
            epv = text[:sep]
            if epv.isdecimal():
                self.epoch = epv
                # skip epoch version
                text = text[sep+1:]

        if ignore_prefix and text.startswith(ignore_prefix):
            text = text[len(ignore_prefix):]
        if ignore_suffix and text.endswith(ignore_suffix):
            text = text[:-len(ignore_suffix)]

        import re

        for ignored in self._ignored_pattern:
            text = re.sub(ignored, '', text, count=1)

        t = tuple(chunk for chunk in _iter_version_text(text))

        self.__tuple = t

    @property
    def tuple(self):
        return self.__tuple

    @property
    def ignored_prefix(self):
        return self.__ignore_prefix

    @property
    def ignored_suffix(self):
        return self.__ignore_suffix

    @classmethod
    def from_text(cls, text):
        obj = cls(text)
        return obj

    @classmethod
    def normalized(cls, *vers):
        '''
        params:
        - vers: The iterable of versions
        '''

        if not vers:
            return tuple()

        max_len = 0
        max_ver = None
        vs = []
        for v in vers:
            if type(v) is not cls:
                v = cls(v)

            if len(v) > max_len:
                max_len = len(v)
                max_ver = v

            vs.append(v)

        return tuple(v.__normalized(max_ver) for v in vs)

    def __normalized(self, other):
        if self.__tuple and self.__tuple[-1].type == _wildcard_type:
            return self.__tuple + (VersionChunk(_wildcard),) * (len(other.__tuple) - len(self.__tuple))

        return self.__tuple + tuple(type(c)() for c in other.__tuple[len(self.__tuple):])

    def __bool__(self):
        return bool(self.__text)

    def __len__(self):
        return len(self.__tuple)

    def __repr__(self):
        return f'{self.__class__.__name__}{self.__tuple}'

    def __str__(self):
        text = self.__text if self.__text else '.'.join([str(chunk) for chunk in self.__tuple])
        return text

    def __eq__(self, other):
        me, other = self.normalized(self, other)
        return me == other

    def __ne__(self, other):
        me, other = self.normalized(self, other)
        return me != other

    def __lt__(self, other):
        for a, b in zip(*self.normalized(self, other)):
            if a < b:
                return True
            elif a > b:
                return False

        return False

    def __le__(self, other):
        me, other = self.normalized(self, other)
        return me <= other

    def __gt__(self, other):
        for a, b in zip(*self.normalized(self, other)):
            if a > b:
                return True
            elif a < b:
                return False

        return False

    def __ge__(self, other):
        me, other = self.normalized(self, other)
        return me >= other
