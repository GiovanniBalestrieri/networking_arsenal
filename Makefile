.PHONY: all lint test dist
VERSION ?= dev
NAME := networking_arsenal-$(VERSION)

all: lint test

lint:
	shellcheck -x *.sh lib/*.sh diagnostics/*/*.sh tests/helper.bash tests/mocks/*

test:
	bats tests
	python3 -B -m unittest discover -s tests -p 'test_*.py'

dist:
	mkdir -p dist
	git archive --prefix=$(NAME)/ -o dist/$(NAME).tar.gz HEAD
	cd dist && sha256sum $(NAME).tar.gz > $(NAME).tar.gz.sha256
