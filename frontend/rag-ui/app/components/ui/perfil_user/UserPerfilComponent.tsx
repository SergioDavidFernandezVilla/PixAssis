import Image from "next/image";

type UserPerfilProps = {
  name: string;
  email?: string;
  image?: string;
};

export default function UserPerfilComponent({
  name,
  email,
  image,
}: UserPerfilProps) {
  return (
    <nav className="">
      <div className="p-4 flex flex-col gap-4 items-center">
        {/* Avatar */}
        <div className="flex items-center gap-2">
          {image ? (
            <Image
              src={image}
              alt={name}
              width={40}
              height={40}
              className="rounded-full"
            />
          ) : (
            <div className="w-10 h-10 rounded-full bg-gray-300 flex items-center justify-center">
              <span className="text-lg font-bold">
                {name.charAt(0).toUpperCase()}
              </span>
            </div>
          )}
          <div className="flex flex-col">
            <span className="font-medium">{name}</span>
            {email && <span className="text-xs text-gray-500">{email}</span>}
          </div>
        </div>
      </div>
    </nav>
  );
}
