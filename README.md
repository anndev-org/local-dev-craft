# Local Dev Craft

Companion code for the Local Dev Craft blog series: an event-driven, scale-to-zero
processing platform on a laptop, with kind, KEDA and open-source infrastructure.

Each part of the series has its own folder with everything the post uses:

| Folder | Post |
|---|---|
| [`part2/`](part2/) | Dropping the mock: SeaweedFS and RabbitMQ |

Part 1 (kind, KEDA and LocalStack) has all its code inline in the post.

Everything here is for a laptop: the passwords in the manifests are demo values,
and the storage is thrown away with the pods.

## License

[Apache License 2.0](LICENSE). `part2/worker/filer.proto` is copied from
[SeaweedFS](https://github.com/seaweedfs/seaweedfs), which is also Apache 2.0.
