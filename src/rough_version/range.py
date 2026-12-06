from rough_version import RoughVersion

class RangeElement:
    def __init__(self, value):
        if isinstance(value, str):
            value = RoughVersion(value)
        self.__value = value

    @property
    def value(self):
        return self.__value

    def __bool__(self):
        return self.__value is None or bool(self.__value)

    def __eq__(self, other):
        return type(self) == type(other) and self.__value == other.__value

    def __repr__(self):
        return f'{__class__.__name__}({str(self)})'

    def __str__(self):
        return f'={str(self.value)}'

    def __contains__(self, other):
        if isinstance(other, str):
            other = RangeElement(RoughVersion(other))
        elif isinstance(other, RoughVersion):
            other = RangeElement(other)

        return self.op(other)

    def op(self, other):
        return self.value == other.value

class RangeNOT(RangeElement):
    def __init__(self, value):
        if not isinstance(value, RangeElement):
            raise TypeError
        super().__init__(value)

    def __str__(self):
        return f'NOT({str(self.value)})'

    def op(self, other):
        return not self.value.op(other)

# Alias
RangeEQ = RangeElement
RangeNE = RangeNOT

class RangeAll(RangeElement):
    def __init__(self):
        super().__init__(None)

    def __str__(self):
        return f'*'

    def op(self, other):
        return True

class RangeLT(RangeElement):
    def __str__(self):
        return f'<{str(self.value)}'

    def op(self, other):
        return other.value < self.value

class RangeLE(RangeElement):
    def __str__(self):
        return f'<={str(self.value)}'

    def op(self, other):
        return other.value <= self.value

class RangeGT(RangeElement):
    def __str__(self):
        return f'>{str(self.value)}'

    def op(self, other):
        return other.value > self.value

class RangeGE(RangeElement):
    def __str__(self):
        return f'>={str(self.value)}'

    def op(self, other):
        return other.value >= self.value

class RangeVector(RangeElement):
    def __init__(self, values):
        super().__init__([v for v in values if v])

    def __str__(self):
        return '(' + ','.join(str(v) for v in self.value) + ')'

    def op(self, other):
        return any(elm.op(other) for elm in self.value)

class RangeVectorAny(RangeVector):
    def __str__(self):
        return f'any{super().__str__()}'

class RangeVectorAll(RangeVector):
    def __str__(self):
        return f'all{super().__str__()}'

    def op(self, other):
        return all(elm.op(other) for elm in self.value)

class RangeObject:
    def __init__(self,
        ranges,
        ignore_prefix: str = '',
        ignore_suffix: str = '',
    ):
        if not isinstance(ranges, str):
            raise TypeError

        self.__ignore_prefix = ignore_prefix
        self.__ignore_suffix = ignore_suffix
        self.__elms = self.__parse_range_string(ranges,
                        ignore_prefix = self.__ignore_prefix,
                        ignore_suffix = self.__ignore_suffix)

    def __repr__(self):
        return f'{__class__.__name__}({str(self)})'

    def __str__(self):
        return f'{str(self.element)}'

    @property
    def element(self):
        return self.__elms

    @property
    def ignore_prefix(self):
        return self.__ignore_prefix

    @property
    def ignore_suffix(self):
        return self.__ignore_suffix

    def __eq__(self, other):
        return self.__elms == other.__elms

    def __contains__(self, version):
        return self.op(version)

    def op(self, version):
        if isinstance(version, str):
            version = RoughVersion(version,
                        ignore_prefix = self.ignore_prefix,
                        ignore_suffix = self.ignore_suffix)

        version = RangeElement(version)
        return self.__elms.op(version)

    @classmethod
    def __parse_range_string(cls, range_text, ignore_prefix='', ignore_suffix=''):
        def parse_element(text):
            text = text.strip()
            rangeObj = None
            if text in ('*'):
                rangeObj = RangeAll()
            elif text.startswith('['):
                v = RoughVersion(text[1:],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RangeGE(v)
            elif text.startswith('>='):
                v = RoughVersion(text[2:],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RangeGE(v)
            elif text.startswith('('):
                v = RoughVersion(text[1:],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RangeGT(v)
            elif text.startswith('>'):
                v = RoughVersion(text[1:],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RangeGT(v)
            elif text.endswith(']'):
                v = RoughVersion(text[:-1],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RangeLE(v)
            elif text.startswith('<='):
                v = RoughVersion(text[2:],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RagneLE(v)
            elif text.endswith(')'):
                v = RoughVersion(text[:-1],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RangeLT(v)
            elif text.startswith('<'):
                v = RoughVersion(text[1:],
                        ignore_prefix = ignore_prefix,
                        ignore_suffix = ignore_suffix)
                rangeObj = RangeLT(v)

            if rangeObj is None:
                raise TypeError

            return rangeObj

        def parse_all(text):
            if text in ('*', '[0,]', '>=0'):
                return RangeAll()

            return RangeVectorAll(parse_element(r) for r in text.split(','))

        def parse_any(chunkRange):
            return RangeVectorAny(parse_all(r) for r in chunkRange)

        def find_ket(range_text):
            for i, c in enumerate(range_text):
                if c in (']', ')'):
                    return i

            return -1

        chunks = []
        if range_text.startswith('[') or range_text.startswith('('):
            while range_text:
                chunk_end = find_ket(range_text)
                chunk = range_text[:chunk_end + 1]
                chunks.append(chunk)
                range_text = range_text[chunk_end + 2:]

        elif range_text.startswith('<') or range_text.startswith('>'):
            chunks = [chunk.replace(' ', ',') for chunk in range_text.split(',')]

        else:
            chunks = [range_text,]

        return parse_any(chunks)
